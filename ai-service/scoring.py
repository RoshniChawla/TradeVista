
from numpy import negative


def _number(value):
    """Return a number, or None when the value is unavailable."""
    if value is None or isinstance(value, bool):
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _clamp(value, minimum=0, maximum=100):
    return max(minimum, min(maximum, value))


def _add_reason(reasons, message):
    """Keep explanations short and readable."""
    if message:
        reasons.append(message)


def evaluate(evidence):
    """
    Evaluate one stock using its available evidence.

    Returns:
        {
            "scores": {
                "Technician": {"score": 0-100, "reasons": [...]},
                "Fundamentalist": {"score": 0-100, "reasons": [...]},
                "Newsdesk": {"score": 0-100, "reasons": [...]},
                "Bull": {"score": 0-100, "reasons": [...]},
                "Bear": {"score": 0-100, "reasons": [...]}
            },
            "verdict": {
                "winner": "...",
                "verdict": "BUY/WATCH/AVOID",
                "confidence": 1-10,
                "rationale": "...",
                "key_catalyst": "...",
                "bull_score": 0-100,
                "bear_score": 0-100,
                "net": ...
            }
        }
    """

    price = evidence.get("price") or {}
    technicals = evidence.get("technicals") or {}
    analyst = evidence.get("analyst") or {}
    news = evidence.get("news") or {}

    
    # --------------------------------------------------
    # 1. TECHNICIAN: weighted technical indicators
    # --------------------------------------------------
    tech_reasons = []
    weighted_scores = []

    trend = str(technicals.get("trend") or "").lower()
    rvol = _number(technicals.get("rvol"))
    sma = _number(technicals.get("price_vs_sma_pct"))
    momentum = _number(technicals.get("window_return_pct"))
    change = _number(price.get("day_change_pct"))

    ema = _number(technicals.get("ema"))
    rsi = _number(technicals.get("rsi"))
    macd = _number(technicals.get("macd"))
    macd_signal = _number(technicals.get("macd_signal"))
    latest_price = _number(price.get("live"))

    def add_indicator(score, weight):
        weighted_scores.append((score, weight))

    # 1. Trend: SMA and EMA (30%).
    trend_signals = []

    if sma is not None:
        if sma > 0:
            trend_signals.append(100)
            _add_reason(tech_reasons, "Price is above its 20-period SMA.")
        elif sma < 0:
            trend_signals.append(0)
            _add_reason(tech_reasons, "Price is below its 20-period SMA.")
        else:
            trend_signals.append(50)

    if latest_price is not None and ema is not None:
        if latest_price > ema:
            trend_signals.append(100)
            _add_reason(
                tech_reasons,
                f"Price is above its 20-period EMA ({ema:.2f})."
            )
        elif latest_price < ema:
            trend_signals.append(0)
            _add_reason(
                tech_reasons,
                f"Price is below its 20-period EMA ({ema:.2f})."
            )
        else:
            trend_signals.append(50)

    if trend_signals:
        add_indicator(sum(trend_signals) / len(trend_signals), 30)

    elif trend in ("up", "down", "sideways"):
        trend_score = {
            "up": 100,
            "down": 0,
            "sideways": 50
        }[trend]
        add_indicator(trend_score, 30)
        _add_reason(tech_reasons, f"Price trend is {trend}.")

    else:
        _add_reason(tech_reasons, "Trend data unavailable.")

    # 2. Momentum: RSI and MACD (30%).
    momentum_signals = []

    if rsi is not None:
        if rsi < 30:
            rsi_score = 40
        elif rsi < 50:
            rsi_score = 40 + (rsi - 30)
        elif rsi < 70:
            rsi_score = 60 + (rsi - 50)
        else:
            rsi_score = max(50, 80 - (rsi - 70) * 1.5)

        if rsi >= 70:
            _add_reason(
                tech_reasons,
                f"RSI indicates potentially overbought conditions ({rsi:.2f})."
            )
        elif rsi >= 50:
            _add_reason(
                tech_reasons,
                f"RSI indicates positive momentum ({rsi:.2f})."
            )
        elif rsi >= 30:
            _add_reason(
                tech_reasons,
                f"RSI indicates weaker momentum ({rsi:.2f})."
            )
        else:
            _add_reason(
                tech_reasons,
                f"RSI indicates potentially oversold conditions ({rsi:.2f})."
            )

        momentum_signals.append(rsi_score)

    if macd is not None and macd_signal is not None:
        if macd > macd_signal:
            momentum_signals.append(100)
            _add_reason(
                tech_reasons,
                "MACD is above its signal line."
            )
        elif macd < macd_signal:
            momentum_signals.append(0)
            _add_reason(
                tech_reasons,
                "MACD is below its signal line."
            )
        else:
            momentum_signals.append(50)
            _add_reason(
                tech_reasons,
                "MACD is equal to its signal line."
            )

    if momentum_signals:
        add_indicator(sum(momentum_signals) / len(momentum_signals), 30)

    # 3. Relative volume (15%).
    if rvol is not None:
        if rvol >= 2:
            volume_score = 100
            _add_reason(tech_reasons, "Trading volume is significantly elevated.")
        elif rvol >= 1.2:
            volume_score = 75
            _add_reason(tech_reasons, "Trading volume is above its reference level.")
        elif rvol >= 0.8:
            volume_score = 50
            _add_reason(tech_reasons, "Trading volume is near its reference level.")
        else:
            volume_score = 25
            _add_reason(tech_reasons, "Trading volume is relatively weak.")

        add_indicator(volume_score, 15)
    else:
        _add_reason(tech_reasons, "Relative volume unavailable.")

    # 4. Daily price movement (15%).
    if change is not None:
        daily_score = max(0, min(100, 50 + change * 10))
        add_indicator(daily_score, 15)

        if change >= 3:
            _add_reason(tech_reasons, f"Strong positive daily movement ({change:.2f}%).")
        elif change > 0:
            _add_reason(tech_reasons, f"Daily movement is positive ({change:.2f}%).")
        elif change <= -3:
            _add_reason(tech_reasons, f"Significant daily price decline ({change:.2f}%).")
        elif change < 0:
            _add_reason(tech_reasons, f"Daily movement is negative ({change:.2f}%).")

    # 5. Five-session return (10%).
    if momentum is not None:
        return_score = max(0, min(100, 50 + momentum * 5))
        add_indicator(return_score, 10)

        if momentum > 0:
            _add_reason(tech_reasons, "Five-session price return is positive.")
        elif momentum < 0:
            _add_reason(tech_reasons, "Five-session price return is negative.")

    # Normalize weights when some indicators are unavailable.
    total_weight = sum(weight for _, weight in weighted_scores)

    if total_weight > 0:
        tech_score = round(
            sum(score * weight for score, weight in weighted_scores)
            / total_weight
        )
    else:
        tech_score = 50
        _add_reason(
            tech_reasons,
            "Insufficient technical data; using neutral score."
        )

    tech_score = _clamp(tech_score)


    
    # --------------------------------------------------
    # 2. FUNDAMENTALIST: valuation and financial health
    # --------------------------------------------------
    fund_score = 50
    fund_reasons = []

    upside = _number(analyst.get("upside_pct"))
    sell_pct = _number(analyst.get("sell_pct"))
    buy_pct = _number(analyst.get("buy_pct"))
    consensus = str(analyst.get("consensus") or "").lower()
    num_analysts = _number(analyst.get("num_analysts"))

    valuation = analyst.get("valuation") or {}

    trailing_pe = _number(valuation.get("trailing_pe"))
    forward_pe = _number(valuation.get("forward_pe"))
    price_to_book = _number(valuation.get("price_to_book"))
    roe = _number(valuation.get("return_on_equity"))
    profit_margin = _number(valuation.get("profit_margins"))
    debt_to_equity = _number(valuation.get("debt_to_equity"))

    # Analyst coverage.
    if num_analysts is not None:
        _add_reason(
            fund_reasons,
            f"Analyst coverage: {int(num_analysts)} analysts."
        )

    # 1. Analyst target upside.
    if upside is not None:
        if upside >= 15:
            fund_score += 20
            _add_reason(
                fund_reasons,
                f"Analyst target indicates substantial upside ({upside:.1f}%)."
            )
        elif upside >= 5:
            fund_score += 10
            _add_reason(
                fund_reasons,
                f"Analyst target indicates positive upside ({upside:.1f}%)."
            )
        elif upside < 0:
            fund_score -= 15
            _add_reason(
                fund_reasons,
                f"Analyst target indicates downside ({upside:.1f}%)."
            )
        else:
            _add_reason(
                fund_reasons,
                "Analyst target upside is limited."
            )
    else:
        _add_reason(
            fund_reasons,
            "Analyst target upside unavailable."
        )

    # 2. Analyst sentiment.
    # Use buy percentage OR consensus, not both.
    if buy_pct is not None:
        if buy_pct >= 70:
            fund_score += 12
            _add_reason(
                fund_reasons,
                f"Analyst recommendations are mostly positive ({buy_pct:.1f}% buy)."
            )
        elif buy_pct >= 50:
            fund_score += 6
            _add_reason(
                fund_reasons,
                f"Analyst recommendations are moderately positive ({buy_pct:.1f}% buy)."
            )
        elif buy_pct < 30:
            fund_score -= 12
            _add_reason(
                fund_reasons,
                f"Analyst buy recommendations are limited ({buy_pct:.1f}%)."
            )
        else:
            _add_reason(
                fund_reasons,
                "Analyst recommendations show mixed sentiment."
            )

    else:
        consensus = consensus.replace("_", "").replace(" ", "")

        if consensus == "strongbuy":
            fund_score += 12
            _add_reason(fund_reasons, "Analyst consensus is strongly positive.")
        elif consensus == "buy":
            fund_score += 7
            _add_reason(fund_reasons, "Analyst consensus is positive.")
        elif consensus == "hold":
            _add_reason(fund_reasons, "Analyst consensus is neutral.")
        elif consensus in ("underperform", "sell"):
            fund_score -= 10
            _add_reason(fund_reasons, "Analyst consensus indicates a negative outlook.")
        elif consensus == "strongsell":
            fund_score -= 12
            _add_reason(fund_reasons, "Analyst consensus is strongly negative.")
        else:
            _add_reason(fund_reasons, "Analyst sentiment unavailable.")

    # 3. Return on Equity.
    if roe is not None:
        if roe >= 0.20:
            fund_score += 8
            _add_reason(fund_reasons, f"Strong return on equity ({roe:.1%}).")
        elif roe >= 0.12:
            fund_score += 4
            _add_reason(fund_reasons, f"Moderate return on equity ({roe:.1%}).")
        elif roe < 0.05:
            fund_score -= 6
            _add_reason(fund_reasons, f"Weak return on equity ({roe:.1%}).")

    # 4. Profit margin.
    if profit_margin is not None:
        if profit_margin >= 0.15:
            fund_score += 6
            _add_reason(fund_reasons, f"Strong profit margin ({profit_margin:.1%}).")
        elif profit_margin >= 0.08:
            fund_score += 3
            _add_reason(fund_reasons, f"Moderate profit margin ({profit_margin:.1%}).")
        elif profit_margin < 0:
            fund_score -= 8
            _add_reason(fund_reasons, f"Negative profit margin ({profit_margin:.1%}).")

    # 5. Debt-to-equity.
    if debt_to_equity is not None:
        if debt_to_equity <= 50:
            fund_score += 5
            _add_reason(
                fund_reasons,
                f"Relatively low debt-to-equity ({debt_to_equity:.1f})."
            )
        elif debt_to_equity >= 150:
            fund_score -= 7
            _add_reason(
                fund_reasons,
                f"High debt-to-equity ({debt_to_equity:.1f})."
            )

    # 6. P/E valuation.
    # Prefer forward P/E; use trailing P/E as fallback.
    pe = forward_pe if forward_pe is not None else trailing_pe

    if pe is not None:
        if pe <= 0:
            fund_score -= 5
            _add_reason(
                fund_reasons,
                f"P/E is non-positive ({pe:.2f}); earnings valuation needs caution."
            )
        elif pe <= 15:
            fund_score += 5
            _add_reason(
                fund_reasons,
                f"P/E indicates relatively moderate valuation ({pe:.2f})."
            )
        elif pe <= 25:
            fund_score += 2
            _add_reason(
                fund_reasons,
                f"P/E indicates a moderate valuation ({pe:.2f})."
            )
        elif pe > 40:
            fund_score -= 5
            _add_reason(
                fund_reasons,
                f"P/E indicates a relatively high valuation ({pe:.2f})."
            )
        else:
            _add_reason(
                fund_reasons,
                f"P/E valuation is in the intermediate range ({pe:.2f})."
            )

    # 7. Price-to-Book valuation.
    if price_to_book is not None:
        if price_to_book <= 0:
            _add_reason(
                fund_reasons,
                f"P/B is non-positive ({price_to_book:.2f}); book-value interpretation needs caution."
            )
        elif price_to_book <= 3:
            fund_score += 3
            _add_reason(
                fund_reasons,
                f"P/B indicates a relatively moderate book valuation ({price_to_book:.2f})."
            )
        elif price_to_book > 8:
            fund_score -= 3
            _add_reason(
                fund_reasons,
                f"P/B indicates a relatively high book valuation ({price_to_book:.2f})."
            )
        else:
            _add_reason(
                fund_reasons,
                f"P/B is in the intermediate range ({price_to_book:.2f})."
            )

    fund_score = _clamp(fund_score)


   
    # --------------------------------------------------
    # 3. NEWSDESK: freshness-weighted news sentiment
    # --------------------------------------------------
    news_score = 50
    news_reasons = []

    positive = _number(news.get("positive"))
    negative = _number(news.get("negative"))
    neutral = _number(news.get("neutral"))

    weighted_sentiment = _number(
        news.get("weighted_sentiment")
    )

    headline_count = _number(
        news.get("headline_count")
    )

    if weighted_sentiment is not None and headline_count and headline_count > 0:
        # Weighted sentiment ranges from -1 to +1.
        news_score = round(50 + 40 * weighted_sentiment)

        if weighted_sentiment > 0.2:
            _add_reason(
                news_reasons,
                f"Freshness-weighted news sentiment is positive ({weighted_sentiment:.2f})."
            )
        elif weighted_sentiment < -0.2:
            _add_reason(
                news_reasons,
                f"Freshness-weighted news sentiment is negative ({weighted_sentiment:.2f})."
            )
        else:
            _add_reason(
                news_reasons,
                "Freshness-weighted news sentiment is mixed or neutral."
            )

        _add_reason(
            news_reasons,
            f"News analysis includes {int(headline_count)} headlines."
        )

    elif positive is not None and negative is not None:
        total = positive + negative + (neutral or 0)

        if total > 0:
            sentiment = (positive - negative) / total
            news_score = round(50 + 40 * sentiment)
            _add_reason(
                news_reasons,
                "Using basic headline-count sentiment because weighted data is unavailable."
            )
        else:
            _add_reason(
                news_reasons,
                "No classifiable news items available."
            )
    else:
        _add_reason(
            news_reasons,
            "News sentiment data unavailable."
        )

    news_score = _clamp(news_score)


    
    # --------------------------------------------------
    # 4. BULL: build the positive investment case
    # --------------------------------------------------
    bull_score = round(
        tech_score * 0.40
        + fund_score * 0.40
        + news_score * 0.20
    )

    bull_reasons = []

    # Bull arguments are based on positive evidence.
    if trend == "up":
        bull_reasons.append("The observed price trend is upward.")

    if rvol is not None and rvol >= 1.2:
        bull_reasons.append(
            f"Relative volume is elevated ({rvol:.2f}x)."
        )

    if sma is not None and sma > 0:
        bull_reasons.append(
            "Price is above its moving average."
        )

    if momentum is not None and momentum > 0:
        bull_reasons.append(
            f"Recent price momentum is positive ({momentum:.2f}%)."
        )

    if upside is not None and upside > 0:
        bull_reasons.append(
            f"Analyst target indicates {upside:.2f}% upside."
        )

    if buy_pct is not None and buy_pct >= 50:
        bull_reasons.append(
            f"{buy_pct:.1f}% of analyst recommendations are BUY."
        )

    if positive is not None and negative is not None:
        if positive > negative:
            bull_reasons.append(
                "Positive news items exceed negative news items."
            )

    if not bull_reasons:
        bull_reasons.append(
            "The available evidence does not establish a strong bullish catalyst."
        )

    # --------------------------------------------------
    # 5. BEAR: independently assess downside risks
    # --------------------------------------------------
    bear_score = 20
    bear_reasons = []

    if trend == "down":
        bear_score += 20
        bear_reasons.append(
            "The observed price trend is downward."
        )

    if momentum is not None:
        if momentum <= -5:
            bear_score += 20
            bear_reasons.append(
                f"Strong negative momentum ({momentum:.2f}%)."
            )
        elif momentum < 0:
            bear_score += 10
            bear_reasons.append(
                "Recent price momentum is negative."
            )

    if sma is not None and sma < 0:
        bear_score += 10
        bear_reasons.append(
            "Price is below its moving average."
        )

    if upside is not None:
        if upside <= -10:
            bear_score += 20
            bear_reasons.append(
                "Analyst target indicates substantial downside."
            )
        elif upside < 0:
            bear_score += 10
            bear_reasons.append(
                "Analyst target is below the current price."
            )

    if sell_pct is not None:
        if sell_pct >= 50:
            bear_score += 20
            bear_reasons.append(
                "Analyst selling recommendations are very high."
            )
        elif sell_pct >= 30:
            bear_score += 10
            bear_reasons.append(
                "Analyst selling recommendations are elevated."
            )

    if positive is not None and negative is not None:
        if negative > positive:
            bear_score += 15
            bear_reasons.append(
                "Negative news items exceed positive news items."
            )

    if change is not None:
        if change <= -5:
            bear_score += 15
            bear_reasons.append(
                f"Daily price decline is significant ({change:.2f}%)."
            )
        elif change <= -3:
            bear_score += 8
            bear_reasons.append(
                "The daily price decline warrants caution."
            )

    bear_score = _clamp(bear_score)

    if not bear_reasons:
        bear_reasons.append(
            "No major downside signal was identified in the available evidence."
        )


    # --------------------------------------------------
    # 6. JUDGE: compare independent Bull and Bear cases
    # --------------------------------------------------
    net = bull_score - bear_score

    position = _number(
        (evidence.get("range_52w") or {}).get("position_pct")
    )

    leadership = (
        (position is not None and position >= 60)
        or (rvol is not None and rvol >= 3)
    )

    # Check how much meaningful evidence is actually available.

    has_technical_evidence = any(
        value is not None
        for value in (rvol, sma, momentum, change)
    )

    has_analyst_evidence = (
        any(
            value is not None
            for value in (upside, buy_pct, sell_pct)
        )
        or bool(consensus)
    )

    news_total = (
        (positive or 0)
        + (negative or 0)
        + (neutral or 0)
    )

    has_news_evidence = (
        positive is not None
        and negative is not None
        and news_total > 0
    )

    evidence_count = sum((
        has_technical_evidence,
        has_analyst_evidence,
        has_news_evidence,
    ))

    evidence_count = sum((
        has_technical_evidence,
        has_analyst_evidence,
        has_news_evidence,
    ))

    
    # The Judge considers both cases and explains the key evidence.
    strongest_bull_reason = (
        bull_reasons[0]
        if bull_reasons
        else "No strong bullish argument established."
    )
    strongest_bear_reason = (
        bear_reasons[0]
        if bear_reasons
        else "No major downside argument established."
    )

    if evidence_count < 2:
        verdict = "WATCH"
        confidence = 4
        rationale = (
            "Evidence is incomplete. "
            f"Bull case: {strongest_bull_reason} "
            "More evidence is needed before a strong verdict."
        )

    elif (
        bull_score >= 70
        and bear_score < 45
        and net >= 25
        and leadership
    ):
        verdict = "BUY"
        confidence = min(
            10,
            7 + int(bull_score >= 80) + int(bear_score <= 25)
        )
        rationale = (
        f"Bull case ({bull_score}/100): {strongest_bull_reason} "
        f"Bear case ({bear_score}/100): {strongest_bear_reason} "
        "The bullish score leads, and the available evidence meets "
        "the rule-based BUY criteria."
        )

    elif bear_score >= 65 and net <= -20:
        verdict = "AVOID"
        confidence = min(10, 6 + int(bear_score >= 75))
        rationale = (
            f"Bear case ({bear_score}/100): {strongest_bear_reason} "
            f"Bull case ({bull_score}/100): {strongest_bull_reason} "
            "The downside score outweighs the bullish case."
        )

    else:
        verdict = "WATCH"
        confidence = 5 + int(abs(net) >= 25)
        rationale = (
            f"Bull case ({bull_score}/100): {strongest_bull_reason} "
            f"Bear case ({bear_score}/100): {strongest_bear_reason} "
            "The evidence does not meet the rule-based threshold "
            "for a strong BUY or AVOID verdict."
        )


    # Explain the strongest available catalyst without inventing data.
    if trend == "up" and momentum is not None and momentum > 0:
        catalyst = "Positive price trend and recent momentum"
    elif upside is not None and upside > 0:
        catalyst = "Positive analyst target upside"
    elif positive is not None and negative is not None and positive > negative:
        catalyst = "Positive balance of available news"
    else:
        catalyst = "No clear positive catalyst established"

    return {
        "scores": {
            "Technician": {
                "score": tech_score,
                "reasons": tech_reasons,
            },
            "Fundamentalist": {
                "score": fund_score,
                "reasons": fund_reasons,
            },
            "Newsdesk": {
                "score": news_score,
                "reasons": news_reasons,
            },
            "Bull": {
                "score": bull_score,
                "reasons": bull_reasons,
            },
            "Bear": {
                "score": bear_score,
                "reasons": bear_reasons,
            },
        },
        "verdict": {
            "winner": "Bull" if net > 0 else "Bear" if net < 0 else "Tie",
            "verdict": verdict,
            "confidence": confidence,
            "rationale": rationale,
            "key_catalyst": catalyst,
            "bull_score": bull_score,
            "bear_score": bear_score,
            "net": net,
        },
    }
