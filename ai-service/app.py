
import json
import os
import sqlite3
import threading
import time
import hashlib
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
from scoring import evaluate
from llm import analyze_debate
from data_sources import fetch_stock_data, fetch_company_news

from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
DB_PATH = BASE_DIR / "tradevista_ai.db"
IST = ZoneInfo("Asia/Kolkata")
DAILY_SUMMARY_HOUR = 18
DAILY_SUMMARY_MINUTE = 0
DASHBOARD_PATH = BASE_DIR / "dashboard.html"

app = Flask(__name__, template_folder=str(BASE_DIR))

AGENTS = [
    {"id": "scout", "name": "Scout", "role": "Screens the stock universe for movers",
     "stats": ["Scanned", "Shortlisted"]},
    {"id": "technician", "name": "Technician", "role": "Reads price action, RVOL and trend",
     "stats": ["Analyzed", "Avg RVOL"]},
    {"id": "fundamentalist", "name": "Fundamentalist", "role": "Weighs valuation and analyst targets",
     "stats": ["Covered", "Avg upside"]},
    {"id": "newsdesk", "name": "Newsdesk", "role": "Pulls news and scores sentiment",
     "stats": ["Headlines", "Net tone"]},
    {"id": "bull", "name": "Bull", "role": "Builds the bullish case",
     "stats": ["Cases", "Avg score"]},
    {"id": "bear", "name": "Bear", "role": "Challenges the bullish case",
     "stats": ["Cases", "Avg score"]},
    {"id": "judge", "name": "Judge", "role": "Weighs evidence and issues a verdict",
     "stats": ["Verdicts", "Buy"]},
    {"id": "messenger", "name": "Messenger", "role": "Delivers qualifying Telegram alerts",
     "stats": ["Sent", "Engine"]},
]

state_lock = threading.Lock()
run_lock = threading.Lock()

state = {
    "running": False,
    "mode": "demo",
    "phase": "idle",
    "agents": {
        agent["id"]: {
            "status": "offline",
            "stats": {},
            "message": "Waiting to start"
        }
        for agent in AGENTS
    },
    "kpis": {
        "universe": 0,
        "in_debate": 0,
        "buy_signals": 0,
        "top_pick": None
    },
    "verdicts": [],
    "engine": "deterministic-demo",
    "last_updated": None,
    "error": None
}


def now_ist():
    # Uses the machine's local timezone. Set Windows timezone to IST for IST display.
    return datetime.now().astimezone().isoformat(timespec="seconds")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                mode TEXT NOT NULL,
                engine TEXT,
                status TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS verdicts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                verdict TEXT NOT NULL,
                confidence INTEGER NOT NULL,
                rationale TEXT,
                evidence_json TEXT,
                FOREIGN KEY(run_id) REFERENCES runs(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS telegram_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_key TEXT NOT NULL UNIQUE,
                symbol TEXT NOT NULL,
                verdict TEXT NOT NULL,
                confidence INTEGER NOT NULL,
                status TEXT NOT NULL,
                message TEXT,
                sent_at TEXT,
                error TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS telegram_daily_summaries (
                summary_date TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                sent_at TEXT,
                error TEXT
            )
        """)

        # Recover unfinished runs from previous application sessions.
        conn.execute("""
            UPDATE runs
            SET status = 'interrupted',
                finished_at = ?
            WHERE status IN ('running', 'queued')
        """, (now_ist(),))

        conn.commit()


def load_demo_evidence():
    demo_dir = BASE_DIR / "demo_data"
    bundles = []

    for file_path in sorted(demo_dir.glob("*.json")):
        try:
            data = json.loads(file_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                bundles.append(data)
            elif isinstance(data, list):
                bundles.extend(item for item in data if isinstance(item, dict))
        except (OSError, json.JSONDecodeError):
            app.logger.warning("Could not read demo bundle: %s", file_path.name)

    if not bundles:
        raise RuntimeError(
            "No demo evidence found. Add JSON evidence bundles inside ai-service/demo_data/."
        )

    return bundles



def load_live_evidence():
    """Fetch real historical market data for configured NSE symbols."""
    universe_path = BASE_DIR / "universe.json"

    if not universe_path.exists():
        raise RuntimeError("universe.json was not found.")

    try:
        universe = json.loads(universe_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Could not read universe.json: {exc}") from exc

    # Support either a list of symbols or a dictionary containing symbols.
    if isinstance(universe, dict):
        symbols = universe.get("symbols", [])
    elif isinstance(universe, list):
        symbols = universe
    else:
        symbols = []

    if not symbols:
     raise RuntimeError(
            "universe.json must contain a non-empty list of stock symbols."
        )

    # Limit Live Mode data fetching for controlled testing.
    live_limit = max(
        1,
        int(os.getenv("LIVE_SHORTLIST", str(len(symbols))))
    )
    symbols = symbols[:live_limit]

    bundles = []
    errors = []

    for item in symbols:
        symbol = item.get("symbol") if isinstance(item, dict) else item

        if not isinstance(symbol, str) or not symbol.strip():
            continue

        market_data = fetch_stock_data(symbol)

        if market_data.get("error"):
            errors.append(f"{symbol}: {market_data['error']}")
            continue

        # Fetch company-specific news separately.
        company_name = (
            item.get("name", symbol)
            if isinstance(item, dict)
            else symbol
        )

        news_data = fetch_company_news(
            symbol,
            company_name,
            max_items=10
        )

        # Record news unavailability without stopping stock analysis.
        if news_data.get("error") or news_data.get("headline_count", 0) == 0:
            market_data.setdefault("data_gaps", []).append(
                f"News unavailable for {symbol}."
            )

        # Map fetched data into the schema expected by scoring.py.
        price = market_data.get("price") or {}
        technicals = market_data.get("technicals") or {}
        range_52w = market_data.get("range_52w") or {}

        bundles.append({
            "symbol": market_data["symbol"],
            "name": (
                item.get("name", market_data["symbol"])
                if isinstance(item, dict)
                else market_data["symbol"]
            ),
            "cap_segment": (
                item.get("cap_segment", "unknown")
                if isinstance(item, dict)
                else "unknown"
            ),
            "sector": (
                item.get("sector", "Unknown")
                if isinstance(item, dict)
                else "Unknown"
            ),
            "price": price,
            "range_52w": range_52w,
            "technicals": technicals,
            "analyst": market_data.get("analyst"),
            "news": news_data,
            "data_gaps": market_data.get("data_gaps", []),
            "data_source": "Yahoo Finance historical data",
        })

    if not bundles:
        details = "; ".join(errors[:3]) or "No valid stock symbols were found."
        raise RuntimeError(f"No live stock data could be fetched. {details}")

    if errors:
        app.logger.warning(
            "Some live symbols could not be fetched: %s",
            "; ".join(errors)
        )

    return bundles


def screen_stock_universe(bundles, shortlist_limit=4):
    """
    Rank available stocks using technical screening evidence.
    Returns the highest-scoring candidates first.
    """

    def number(value):
        try:
            if value is None:
                return None
            result = float(value)
            return result if result == result else None
        except (TypeError, ValueError):
            return None

    def clamp(value):
        return max(0, min(100, value))

    ranked = []

    for evidence in bundles:
        price = evidence.get("price") or {}
        technicals = evidence.get("technicals") or {}
        range_52w = evidence.get("range_52w") or {}

        signals = []
        reasons = []

        def add_signal(score, weight):
            if score is not None:
                signals.append((clamp(score), weight))

        # 1. Trend: 30%.
        sma_pct = number(technicals.get("price_vs_sma_pct"))
        trend = str(technicals.get("trend") or "").lower()

        if sma_pct is not None:
            trend_score = clamp(50 + sma_pct * 8)
            add_signal(trend_score, 30)

            if sma_pct > 0:
                reasons.append("Price is above its 20-period SMA.")
            elif sma_pct < 0:
                reasons.append("Price is below its 20-period SMA.")
            else:
                reasons.append("Price is near its 20-period SMA.")

        elif trend in ("up", "down", "sideways"):
            trend_score = {
                "up": 80,
                "down": 20,
                "sideways": 50
            }[trend]
            add_signal(trend_score, 30)
            reasons.append(f"Reported price trend is {trend}.")

        # 2. Five-session momentum: 25%.
        momentum = number(technicals.get("window_return_pct"))

        if momentum is not None:
            add_signal(50 + momentum * 5, 25)

            if momentum > 0:
                reasons.append("Five-session return is positive.")
            elif momentum < 0:
                reasons.append("Five-session return is negative.")

        # 3. Relative volume: 20%.
        rvol = number(technicals.get("rvol"))

        if rvol is not None:
            if rvol >= 2:
                volume_score = 100
            elif rvol >= 1.2:
                volume_score = 75
            elif rvol >= 0.8:
                volume_score = 50
            else:
                volume_score = 25

            add_signal(volume_score, 20)
            reasons.append(f"Relative volume is {rvol:.2f}.")

        # 4. Daily price movement: 15%.
        daily_change = number(price.get("day_change_pct"))

        if daily_change is not None:
            add_signal(50 + daily_change * 8, 15)

            if daily_change > 0:
                reasons.append("Daily price movement is positive.")
            elif daily_change < 0:
                reasons.append("Daily price movement is negative.")

        # 5. 52-week range position: 10%.
        range_position = number(range_52w.get("position_pct"))

        if range_position is not None:
            add_signal(range_position, 10)
            reasons.append(
                f"52-week range position is {range_position:.1f}%."
            )

        total_weight = sum(weight for _, weight in signals)

        if total_weight:
            scout_score = round(
                sum(score * weight for score, weight in signals)
                / total_weight
            )
        else:
            scout_score = 50
            reasons.append("Insufficient screening data; neutral score used.")

        candidate = dict(evidence)
        candidate["scout_score"] = scout_score
        candidate["scout_reasons"] = reasons

        ranked.append(candidate)

    ranked.sort(
        key=lambda item: item["scout_score"],
        reverse=True
    )

    limit = max(1, int(shortlist_limit))

    return ranked[:limit], ranked


def telegram_is_configured():
    return bool(
        os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        and os.getenv("TELEGRAM_CHAT_ID", "").strip()
    )


def send_telegram_alert(result, mode, run_id):
    """Send one qualifying BUY alert; persist successful sends to prevent repeats."""
    threshold = max(1, min(10, int(os.getenv("CONFIDENCE_THRESHOLD", "7"))))
    if result.get("verdict") != "BUY" or int(result.get("confidence", 0)) < threshold:
        return {"status": "not_eligible", "sent": False}

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return {"status": "not_configured", "sent": False}

    symbol = str(result.get("symbol", "UNKNOWN")).upper()
    confidence = int(result.get("confidence", 0))
    # A repeat of the same symbol/verdict/confidence is sent only once.
    fingerprint = f"{symbol}|BUY|{confidence}"
    alert_key = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()

    with sqlite3.connect(DB_PATH) as conn:
        existing = conn.execute(
            "SELECT status FROM telegram_alerts WHERE alert_key = ?",
            (alert_key,)
        ).fetchone()
        if existing and existing[0] == "sent":
            return {"status": "duplicate", "sent": False}

    price = (result.get("price") or {}).get("live")
    price_text = f"₹{float(price):,.2f}" if price is not None else "Unavailable"
    mode_label = "DEMO / synthetic data" if mode == "demo" else "LIVE / latest available market data"
    message = (
        "📊 *TradeVista BUY research alert*\n\n"
        f"*Stock:* {symbol} — {result.get('name', symbol)}\n"
        f"*Verdict:* BUY\n"
        f"*Confidence:* {confidence}/10\n"
        f"*Price:* {price_text}\n"
        f"*Reasoning:* {result.get('rationale', 'Not available')}\n"
        f"*Key catalyst:* {result.get('key_catalyst', 'Not available')}\n\n"
        f"*Data mode:* {mode_label}\n"
        "_Research classification only — not financial advice. No orders placed._"
    )

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        response = requests.post(
            url,
            json={"chat_id": chat_id, "text": message, "parse_mode": "Markdown"},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        if not payload.get("ok"):
            raise RuntimeError(payload.get("description", "Telegram API rejected the message"))

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """INSERT INTO telegram_alerts
                   (alert_key, symbol, verdict, confidence, status, message, sent_at)
                   VALUES (?, ?, 'BUY', ?, 'sent', ?, ?)
                   ON CONFLICT(alert_key) DO UPDATE SET
                       status='sent', message=excluded.message,
                       sent_at=excluded.sent_at, error=NULL""",
                (alert_key, symbol, confidence, message, now_ist()),
            )
            conn.commit()
        return {"status": "sent", "sent": True}
    except (requests.RequestException, ValueError, RuntimeError) as exc:
        app.logger.warning("Telegram alert failed for %s: %s", symbol, exc)
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """INSERT INTO telegram_alerts
                   (alert_key, symbol, verdict, confidence, status, error)
                   VALUES (?, ?, 'BUY', ?, 'failed', ?)
                   ON CONFLICT(alert_key) DO UPDATE SET status='failed', error=excluded.error""",
                (alert_key, symbol, confidence, str(exc)[:500]),
            )
            conn.commit()
        return {"status": "failed", "sent": False, "error": str(exc)}


def update_agent(agent_id, status, stats=None, message=None):
    with state_lock:
        state["agents"][agent_id]["status"] = status
        if stats is not None:
            state["agents"][agent_id]["stats"] = stats
        if message is not None:
            state["agents"][agent_id]["message"] = message
        state["last_updated"] = now_ist()


def set_phase(phase):
    with state_lock:
        state["phase"] = phase
        state["last_updated"] = now_ist()


def run_agents(mode, run_id):
    if not run_lock.acquire(blocking=False):
        return

    try:
        with state_lock:
            state["running"] = True
            state["mode"] = mode
            state["phase"] = "starting"
            state["error"] = None
            state["verdicts"] = []
            state["kpis"] = {
                "universe": 0, "in_debate": 0,
                "buy_signals": 0, "top_pick": None
            }
            for agent in AGENTS:
                state["agents"][agent["id"]] = {
                    "status": "offline", "stats": {},
                    "message": "Waiting to start"
                }

        started_at = now_ist()

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "UPDATE runs SET started_at = ?, status = ? WHERE id = ?",
                (started_at, "running", run_id)
            )
            conn.commit()

        
    
    
        if mode == "demo":
            bundles = load_demo_evidence()
            engine_name = "rule-based scoring (synthetic demo data)"
        else:
            set_phase("fetching-live-data")
            update_agent(
                "scout",
                "working",
                message="Fetching historical market data from Yahoo Finance"
            )
            bundles = load_live_evidence()
            engine_name = "rule-based scoring (Yahoo Finance historical data)"



        with state_lock:
            state["kpis"]["universe"] = len(bundles)

        delay = max(0.0, float(os.getenv("AGENT_DELAY", "0.35")))

        
        # Step 1: Scout
        set_phase("scouting")
        update_agent(
            "scout",
            "working",
            message="Ranking stocks using technical screening evidence"
        )
        time.sleep(delay)

        shortlist_limit = max(
            1,
            int(os.getenv(
                "SCOUT_SHORTLIST",
                os.getenv("DEMO_SHORTLIST", "4")
            ))
        )

        shortlisted, ranked_stocks = screen_stock_universe(
            bundles,
            shortlist_limit
        )

        top_candidate = (
            f"Top candidate: {ranked_stocks[0]['symbol']} "
            f"({ranked_stocks[0]['scout_score']}/100)"
            if ranked_stocks else "No candidates available"
        )

        update_agent(
            "scout",
            "done",
            {
                "Scanned": len(bundles),
                "Shortlisted": len(shortlisted)
            },
            top_candidate
        )


        # Remaining roles become active in pipeline order.
        results = []
        total = len(shortlisted)
        
        llm_success_count = 0
        fallback_count = 0
        telegram_sent = 0
        telegram_failed = 0
        telegram_skipped = 0


        # Process each stock through the analysis pipeline.
        
        # Process each stock through the analysis pipeline.
        for index, evidence in enumerate(shortlisted):

            # Run the traditional research agents first.
            stages = [
                ("technician", "technical", "Calculating technical evidence"),
                ("fundamentalist", "fundamentals", "Reviewing available analyst data"),
                ("newsdesk", "news", "Reviewing available news evidence"),
            ]

            for agent_id, phase, message in stages:
                set_phase(phase)
                update_agent(agent_id, "working", message=message)
                time.sleep(delay)
                update_agent(agent_id, "done", message="Stage complete")

            # Generate the rule-based baseline.
            rule_based_analysis = evaluate(evidence)

            # Run the three independent LLM agents.
            for agent_id, message in [
                ("bull", "Running Bull analysis"),
                ("bear", "Running Bear analysis"),
                ("judge", "Running Judge analysis"),
            ]:
                update_agent(agent_id, "working", message=message)

            llm_analysis = analyze_debate(evidence, rule_based_analysis)

            if llm_analysis is not None:
                analysis = llm_analysis
                llm_success_count += 1

                update_agent("bull", "done", message="LLM Bull analysis completed")
                update_agent("bear", "done", message="LLM Bear analysis completed")
                update_agent("judge", "done", message="LLM Judge analysis completed")
            else:
                analysis = rule_based_analysis
                fallback_count += 1

                update_agent("bull", "done", message="Rule-based Bull fallback used")
                update_agent("bear", "done", message="Rule-based Bear fallback used")
                update_agent("judge", "done", message="Rule-based Judge fallback used")

            decision = analysis["verdict"]

            verdict = str(decision.get("verdict", "WATCH")).upper()
            if verdict not in {"BUY", "WATCH", "AVOID"}:
                verdict = "WATCH"

            confidence = max(
                1,
                min(10, int(decision.get("confidence", 5)))
            )

            result = {
                "symbol": evidence.get("symbol", "UNKNOWN"),
                "name": evidence.get("name", "Unknown stock"),
                "cap_segment": evidence.get("cap_segment", "unknown"),
                "verdict": verdict,
                "confidence": confidence,
                "rationale": str(
                    decision.get("rationale", "Evidence-based analysis.")
                ),
                "key_catalyst": str(
                    decision.get("key_catalyst", "Data unavailable")
                ),
                "price": evidence.get("price", {}),
                "evidence": evidence,
                "scores": analysis.get("scores", {}),
                "bull_score": decision.get("bull_score"),
                "bear_score": decision.get("bear_score"),
                "net": decision.get("net"),
                "analysis_engine": (
                    "LLM multi-agent analysis"
                    if llm_analysis is not None
                    else "Rule-based fallback"
                ),
                "llm_used": llm_analysis is not None,
                "data_source": (
                    "Yahoo Finance historical data + Google News RSS"
                    if mode == "live"
                    else "Synthetic demo data"
                ),
            }

            results.append(result)

            # Update dashboard verdicts and KPIs.
            with state_lock:
                state["verdicts"] = [
                    {
                        key: value
                        for key, value in item.items()
                        if key != "evidence"
                    }
                    for item in results
                ]

                state["kpis"]["in_debate"] = total
                state["kpis"]["buy_signals"] = sum(
                    item["verdict"] == "BUY"
                    for item in results
                )

            # Save the verdict in SQLite.
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute("""
                    INSERT INTO verdicts
                    (run_id, symbol, verdict, confidence, rationale, evidence_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    run_id,
                    result["symbol"],
                    result["verdict"],
                    result["confidence"],
                    result["rationale"],
                    json.dumps(evidence, ensure_ascii=False)
                ))
                conn.commit()

            # Messenger: send qualifying BUY alerts after the verdict is saved.
            update_agent("messenger", "working", {
                "Sent": telegram_sent,
                "Engine": "Telegram API" if telegram_is_configured() else "Not configured",
            }, "Checking BUY verdict against Telegram alert rules")
            delivery = send_telegram_alert(result, mode, run_id)
            if delivery["status"] == "sent":
                telegram_sent += 1
            elif delivery["status"] == "failed":
                telegram_failed += 1
            elif delivery["status"] in {"duplicate", "not_eligible", "not_configured"}:
                telegram_skipped += 1

            update_agent("messenger", "working", {
                "Sent": telegram_sent,
                "Engine": "Telegram API" if telegram_is_configured() else "Not configured",
            }, (
                f"Sent {telegram_sent}; failed {telegram_failed}; skipped {telegram_skipped}"
            ))
    
        # Calculate final statistics from processed evidence.
        evidence_list = [item["evidence"] for item in results]

        def average_available(values):
            valid = [float(v) for v in values if v is not None]
            return round(sum(valid) / len(valid), 2) if valid else None

        technicals_list = [
            item.get("technicals") or {} for item in evidence_list
        ]
        analyst_list = [
            item.get("analyst") or {} for item in evidence_list
        ]
        news_list = [
            item.get("news") or {} for item in evidence_list
        ]

        avg_rvol = average_available(
            item.get("rvol") for item in technicals_list
        )
        avg_upside = average_available(
            item.get("upside_pct") for item in analyst_list
        )
        avg_bull = average_available(
            item.get("bull_score") for item in results
        )
        avg_bear = average_available(
            item.get("bear_score") for item in results
        )

        headlines = sum(
            int(item.get("headline_count") or 0)
            for item in news_list
        )
        positive_news = sum(
            int(item.get("positive") or 0)
            for item in news_list
        )
        negative_news = sum(
            int(item.get("negative") or 0)
            for item in news_list
        )

        if positive_news > negative_news:
            net_tone = "Positive"
        elif negative_news > positive_news:
            net_tone = "Negative"
        elif positive_news == negative_news and headlines > 0:
            net_tone = "Mixed"
        else:
            net_tone = "Unavailable"

        # Complete Technician.
        update_agent("technician", "done", {
            "Analyzed": len(results),
            "Avg RVOL": avg_rvol if avg_rvol is not None else "N/A",
        }, "Technical evidence processed")

        # Complete Fundamentalist.
        update_agent("fundamentalist", "done", {
            "Covered": len(results),
            "Avg upside": (
                f"{avg_upside:.2f}%"
                if avg_upside is not None else "N/A"
            ),
        }, "Available analyst evidence processed")

        # Complete Newsdesk.
        update_agent("newsdesk", "done", {
            "Headlines": headlines,
            "Net tone": net_tone,
        }, "Available news evidence summarized")

        # Final Bull statistics.
        update_agent("bull", "done", {
            "Cases": len(results),
            "Avg score": avg_bull if avg_bull is not None else "N/A",
            "LLM runs": llm_success_count,
            "Fallbacks": fallback_count,
        }, (
            f"LLM completed for {llm_success_count} stocks; "
            f"rule-based fallback for {fallback_count}"
        ))

        # Final Bear statistics.
        update_agent("bear", "done", {
            "Cases": len(results),
            "Avg score": avg_bear if avg_bear is not None else "N/A",
            "LLM runs": llm_success_count,
            "Fallbacks": fallback_count,
        }, (
            f"LLM completed for {llm_success_count} stocks; "
            f"rule-based fallback for {fallback_count}"
        ))

        # Final Judge statistics.
        update_agent("judge", "done", {
            "Verdicts": len(results),
            "Buy": sum(item["verdict"] == "BUY" for item in results),
            "LLM runs": llm_success_count,
            "Fallbacks": fallback_count,
        }, (
            f"LLM completed for {llm_success_count} stocks; "
            f"rule-based fallback for {fallback_count}"
        ))

        # Complete Messenger with delivery totals for this run.
        update_agent("messenger", "done", {
            "Sent": telegram_sent,
            "Engine": "Telegram API" if telegram_is_configured() else "Not configured",
        }, (
            f"Telegram alerts: {telegram_sent} sent, {telegram_failed} failed, "
            f"{telegram_skipped} skipped"
        ))

        # Select the highest-confidence BUY as the top pick.
        top_pick = next(
            (
                item for item in sorted(
                    results,
                    key=lambda x: x["confidence"],
                    reverse=True
                )
                if item["verdict"] == "BUY"
            ),
            None
        )

        with state_lock:
            state["kpis"]["top_pick"] = (
                {
                    "symbol": top_pick["symbol"],
                    "name": top_pick["name"],
                    "confidence": top_pick["confidence"],
                }
                if top_pick else None
            )
            state["engine"] = (
                "LLM multi-agent analysis"
                if llm_success_count > 0
                else "rule-based scoring"
            )
            state["phase"] = "completed"
            state["error"] = None

        # Mark the run as successfully completed.
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "UPDATE runs SET finished_at = ?, engine = ?, status = ? WHERE id = ?",
                (
                    now_ist(),
                    state["engine"],
                    "completed",
                    run_id
                )
            )
            conn.commit()



    
    except Exception as exc:
        app.logger.exception("Agent run failed")

        with state_lock:
            state["running"] = False
            state["phase"] = "error"
            state["error"] = str(exc)
            state["last_updated"] = now_ist()

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "UPDATE runs SET finished_at = ?, status = ? WHERE id = ?",
                (now_ist(), "error", run_id)
            )
            conn.commit()

    finally:
        with state_lock:
            state["running"] = False

        run_lock.release()



@app.get("/")
def index():
    return render_template("dashboard.html")


@app.post("/start")
def start():
    body = request.get_json(silent=True) or {}
    mode = body.get("mode", "demo")

    if mode not in {"demo", "live"}:
        return jsonify({"error": "mode must be demo or live"}), 400

    with state_lock:
        if state["running"]:
            return jsonify({"error": "An agent run is already in progress"}), 409

    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "INSERT INTO runs (started_at, mode, status) VALUES (?, ?, ?)",
            (now_ist(), mode, "queued")
        )
        run_id = cursor.lastrowid
        
                # Recover runs left unfinished by a previous application shutdown.
        conn.execute("""
            UPDATE runs
            SET status = 'interrupted',
                finished_at = ?
            WHERE status IN ('running', 'queued')
        """, (now_ist(),))
        conn.commit()

    thread = threading.Thread(
        target=run_agents, args=(mode, run_id), daemon=True
    )
    thread.start()
    return jsonify({"ok": True, "run_id": run_id, "mode": mode}), 202


@app.get("/status")
def status():
    with state_lock:
        snapshot = json.loads(json.dumps(state))
    return jsonify(snapshot)


@app.post("/telegram/daily-summary")
def telegram_daily_summary():
    """Send a summary of completed research verdicts recorded today."""
    if not telegram_is_configured():
        return jsonify({"ok": False, "error": "Telegram is not configured. Check TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env."}), 503

    local_now = datetime.now(IST)
    day_start_dt = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    day_start = day_start_dt.isoformat(timespec="seconds")
    day_end = (day_start_dt + timedelta(days=1)).isoformat(timespec="seconds")
    scheduled = request.args.get("scheduled") == "1"
    summary_date = local_now.date().isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        already_sent = conn.execute(
            "SELECT 1 FROM telegram_daily_summaries WHERE summary_date = ? AND status = 'sent'",
            (summary_date,),
        ).fetchone()

    if already_sent:
        return jsonify({"ok": True, "message": "Today's daily summary was already sent."})

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT v.symbol, v.verdict, v.confidence, v.rationale, r.mode, r.started_at
            FROM verdicts v
            JOIN runs r ON r.id = v.run_id
            WHERE r.status = 'completed'
              AND r.started_at >= ? AND r.started_at < ?
            ORDER BY v.confidence DESC, v.symbol ASC
        """, (day_start, day_end)).fetchall()

    if not rows:
        return jsonify({"ok": False, "error": "No completed research results are recorded for today yet. Run TradeVista first."}), 404

    counts = {name: sum(1 for row in rows if row["verdict"] == name) for name in ("BUY", "WATCH", "AVOID")}
    buys = [row for row in rows if row["verdict"] == "BUY"]
    top_buy = max(buys, key=lambda row: row["confidence"]) if buys else None
    modes = sorted({str(row["mode"]).upper() for row in rows})
    mode_label = ", ".join(modes)

    lines = [
        "📊 TRADEVISTA — DAILY RESEARCH SUMMARY",
        f"Date: {local_now.strftime('%d %b %Y')}",
        f"Completed stock analyses: {len(rows)}",
        "",
        f"🟢 BUY: {counts['BUY']}",
        f"🟡 WATCH: {counts['WATCH']}",
        f"🔴 AVOID: {counts['AVOID']}",
        "",
    ]
    if top_buy:
        lines.extend([
            f"Top BUY candidate: {top_buy['symbol']}",
            f"Confidence: {top_buy['confidence']}/10",
            f"Reason: {(top_buy['rationale'] or 'Not available')[:500]}",
        ])
    else:
        lines.append("No BUY verdict was recorded today.")
    lines.extend(["", f"Data mode(s): {mode_label}", "Research summary only — not financial advice. No orders placed."])
    message = "\n".join(lines)

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": message},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        if not payload.get("ok"):
            raise RuntimeError(payload.get("description", "Telegram API rejected the summary"))
    except (requests.RequestException, ValueError, RuntimeError) as exc:
        app.logger.warning("Daily Telegram summary failed: %s", exc)
        with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO telegram_daily_summaries (summary_date, status, error) VALUES (?, 'failed', ?)",
                    (summary_date, str(exc)[:250]),
                )
                conn.commit()
        return jsonify({"ok": False, "error": f"Telegram delivery failed: {str(exc)[:250]}"}), 502

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO telegram_daily_summaries (summary_date, status, sent_at, error) VALUES (?, 'sent', ?, NULL)",
            (summary_date, datetime.now(IST).isoformat(timespec="seconds")),
        )
        conn.commit()

    return jsonify({
        "ok": True,
        "message": "Daily research summary sent to Telegram.",
        "stocks_analyzed": len(rows),
        "counts": counts,
        "top_buy": top_buy["symbol"] if top_buy else None,
    })


@app.get("/config")
def config():
    return jsonify({
        "brand": os.getenv("BRAND", "TradeVista AI"),
        "agent_count": len(AGENTS),
        "confidence_threshold": int(os.getenv("CONFIDENCE_THRESHOLD", "7")),
        "telegram_configured": telegram_is_configured(),
        "mode_options": ["demo", "live"],
        "live_mode_ready": True
    })


def daily_summary_scheduler():
    """Send one automatic Telegram summary per day at 18:00 Asia/Kolkata."""
    app.logger.info("Daily Telegram summary scheduler started (18:00 IST).")
    while True:
        now = datetime.now(IST)
        scheduled_time = now.replace(
            hour=DAILY_SUMMARY_HOUR, minute=DAILY_SUMMARY_MINUTE,
            second=0, microsecond=0,
        )
        if now >= scheduled_time:
            day_key = now.date().isoformat()
            with sqlite3.connect(DB_PATH) as conn:
                sent = conn.execute(
                    "SELECT 1 FROM telegram_daily_summaries WHERE summary_date = ? AND status = 'sent'",
                    (day_key,),
                ).fetchone()
            if not sent:
                try:
                    with app.test_client() as client:
                        response = client.post("/telegram/daily-summary?scheduled=1")
                        if response.status_code not in (200, 404):
                            app.logger.warning(
                                "Scheduled daily summary returned HTTP %s: %s",
                                response.status_code, response.get_data(as_text=True)[:250],
                            )
                except Exception:
                    app.logger.exception("Scheduled Telegram summary attempt failed")
        time.sleep(30)



init_db()

if __name__ == "__main__":
    scheduler_thread = threading.Thread(
        target=daily_summary_scheduler, name="telegram-daily-summary", daemon=True
    )
    scheduler_thread.start()
    port = int(os.getenv("PORT", "5000"))
    print(f"TradeVista AI service: http://127.0.0.1:{port}")
    print("Automatic Telegram daily summary: 6:00 PM IST")
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
