
import json
import os
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path
from turtle import mode
from scoring import evaluate
from llm import analyze_debate
from data_sources import fetch_stock_data, fetch_company_news

from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
DB_PATH = BASE_DIR / "tradevista_ai.db"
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
        update_agent("scout", "working", message="Screening evidence bundles")
        time.sleep(delay)
        if mode == "live":
            shortlisted = bundles
        else:
            shortlisted = bundles[:max(1, int(os.getenv("DEMO_SHORTLIST", "4")))]
        update_agent("scout", "done", {
            "Scanned": len(bundles),
            "Shortlisted": len(shortlisted)
        }, "Shortlist ready")

        # Remaining roles become active in pipeline order.
        results = []
        total = len(shortlisted)
        
        llm_success_count = 0
        fallback_count = 0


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

        # Messenger is not connected to Telegram yet.
        update_agent("messenger", "done", {
            "Sent": 0,
            "Engine": "Not configured",
        }, "Telegram delivery not implemented yet")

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


@app.get("/config")
def config():
    return jsonify({
        "brand": os.getenv("BRAND", "TradeVista AI"),
        "agent_count": len(AGENTS),
        "confidence_threshold": int(os.getenv("CONFIDENCE_THRESHOLD", "7")),
        "mode_options": ["demo", "live"],
        "live_mode_ready": True
    })


init_db()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    print(f"TradeVista AI service: http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
