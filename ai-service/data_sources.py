
import logging
import math
import requests
import xml.etree.ElementTree as ET

from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

import yfinance as yf

from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def safe_float(value):
    """Convert a value to a finite float or None."""
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def fetch_stock_data(symbol, period="1y"):
    """
    Fetch historical NSE stock data and calculate indicators.

    Note: The latest daily close is not necessarily a real-time quote.
    """

    if not isinstance(symbol, str) or not symbol.strip():
        return {"symbol": symbol, "error": "Invalid stock symbol."}

    ticker = symbol.strip().upper()

    if not ticker.endswith(".NS"):
        ticker += ".NS"

    try:
        stock = yf.Ticker(ticker)

        history = stock.history(
            period=period,
            interval="1d",
            auto_adjust=True
        )

        if history.empty:
            return {
                "symbol": ticker,
                "error": "No historical data available."
            }

        # Keep only valid closing-price rows.
        history = history.dropna(subset=["Close"]).copy()

        if len(history) < 2:
            return {
                "symbol": ticker,
                "error": "Insufficient closing-price history."
            }

        latest = history.iloc[-1]
        previous = history.iloc[-2]

        latest_price = safe_float(latest["Close"])
        previous_close = safe_float(previous["Close"])

        if latest_price is None or previous_close is None:
            return {
                "symbol": ticker,
                "error": "Invalid closing-price values."
            }

        day_change_pct = (
            ((latest_price - previous_close) / previous_close) * 100
            if previous_close != 0 else None
        )

        
        close = history["Close"]

        # Simple Moving Average (20 periods).
        sma = (
            safe_float(close.tail(20).mean())
            if len(close) >= 20 else None
        )

        # Exponential Moving Average (20 periods).
        ema = (
            safe_float(close.ewm(span=20, adjust=False).mean().iloc[-1])
            if len(close) >= 20 else None
        )

        # Relative Strength Index (14 periods).
        rsi = None

        if len(close) >= 15:
            delta = close.diff()
            gains = delta.clip(lower=0)
            losses = -delta.clip(upper=0)

            avg_gain = gains.rolling(14).mean()
            avg_loss = losses.rolling(14).mean()

            latest_gain = safe_float(avg_gain.iloc[-1])
            latest_loss = safe_float(avg_loss.iloc[-1])

            if latest_gain is not None and latest_loss is not None:
                if latest_loss == 0:
                    rsi = 100.0 if latest_gain > 0 else 50.0
                else:
                    rs = latest_gain / latest_loss
                    rsi = safe_float(100 - (100 / (1 + rs)))

        # MACD (12, 26, 9).
        macd = None
        macd_signal = None
        macd_histogram = None

        if len(close) >= 35:
            ema_12 = close.ewm(span=12, adjust=False).mean()
            ema_26 = close.ewm(span=26, adjust=False).mean()

            macd_line = ema_12 - ema_26
            signal_line = macd_line.ewm(
                span=9, adjust=False
            ).mean()

            macd = safe_float(macd_line.iloc[-1])
            macd_signal = safe_float(signal_line.iloc[-1])
            macd_histogram = safe_float(
                macd_line.iloc[-1] - signal_line.iloc[-1]
            )


        # Relative volume compared with previous five sessions.
        rvol = None

        volume = history["Volume"].dropna()

        if len(volume) >= 6:
            average_volume = safe_float(volume.iloc[-6:-1].mean())
            latest_volume = safe_float(volume.iloc[-1])

            if average_volume and latest_volume is not None:
                rvol = latest_volume / average_volume

        # Five-session momentum.
        momentum = None

        if len(close) >= 6:
            reference_price = safe_float(close.iloc[-6])

            if reference_price:
                momentum = (
                    (latest_price / reference_price) - 1
                ) * 100

        # 52-week range.
        range_high = None
        range_low = None
        position_pct = None

        if len(history) >= 200:
            high_values = history["High"].dropna().tail(252)
            low_values = history["Low"].dropna().tail(252)

            if not high_values.empty and not low_values.empty:
                range_high = safe_float(high_values.max())
                range_low = safe_float(low_values.min())

                if (
                    range_high is not None
                    and range_low is not None
                    and range_high > range_low
                ):
                    position_pct = (
                        (latest_price - range_low)
                        / (range_high - range_low)
                    ) * 100

        trend = (
            "up" if sma is not None and latest_price > sma
            else "down" if sma is not None and latest_price < sma
            else "sideways"
        )

        # Extract latest daily OHLC values from the same row.
        day_open = safe_float(latest.get("Open"))
        day_high = safe_float(latest.get("High"))
        day_low = safe_float(latest.get("Low"))
        latest_volume = safe_float(latest.get("Volume"))
        # Fetch analyst recommendations and fundamental metrics.
        analyst_data = fetch_analyst_data(stock, latest_price)

        result = {
            "symbol": ticker,
            "name": None,

            "price": {
                "live": latest_price,
                "prev_close": previous_close,
                "day_change_pct": safe_float(day_change_pct),
                "day_open": day_open,
                "day_high": day_high,
                "day_low": day_low,
                "volume": (
                    int(latest_volume)
                    if latest_volume is not None else None
                ),
                "data_timestamp": str(history.index[-1]),
                "price_type": "latest_available_daily_close"
            },

            "range_52w": {
                "high": range_high,
                "low": range_low,
                "position_pct": safe_float(position_pct)
            },

            "technicals": {
                "sma": sma,
                "price_vs_sma_pct": (
                    safe_float((latest_price / sma - 1) * 100)
                    if sma else None
                ),
                "rvol": safe_float(rvol),
                "window_return_pct": safe_float(momentum),
                "trend": trend,
                "ema": ema,
                "rsi": rsi,
                "macd": macd,
                "macd_signal": macd_signal,
                "macd_histogram": macd_histogram
            },

            "analyst": analyst_data,
            "news": None,
            "data_gaps": [],

            "fetched_at": datetime.now().astimezone().isoformat()
        }

        if any(
            value is None
            for value in (day_open, day_high, day_low)
        ):
            result["data_gaps"].append(
                "One or more daily OHLC values are unavailable."
            )

        if range_high is None:
            result["data_gaps"].append(
                "Insufficient history for a 52-week range."
            )

        if rvol is None:
            result["data_gaps"].append(
                "Relative volume unavailable."
            )

        if analyst_data is None:
            result["data_gaps"].append(
            "Analyst recommendations and target prices unavailable."
    )

        return result

    except Exception as exc:
        logger.exception("Failed to fetch %s", ticker)

        return {
            "symbol": ticker,
            "error": f"Market data fetch failed: {type(exc).__name__}"
        }


def fetch_analyst_data(stock, current_price):
    """
    Fetch analyst recommendations and fundamental metrics.
    Missing Yahoo Finance fields remain None.
    """

    try:
        info = stock.get_info()

        target_mean = safe_float(info.get("targetMeanPrice"))
        target_high = safe_float(info.get("targetHighPrice"))
        target_low = safe_float(info.get("targetLowPrice"))

        upside_pct = None

        if target_mean is not None and current_price:
            upside_pct = (
                (target_mean / current_price) - 1
            ) * 100

        analyst = {
            "consensus": info.get("recommendationKey"),
            "num_analysts": info.get("numberOfAnalystOpinions"),
            "target_mean": target_mean,
            "target_high": target_high,
            "target_low": target_low,
            "upside_pct": safe_float(upside_pct),

            "valuation": {
                "trailing_pe": safe_float(info.get("trailingPE")),
                "forward_pe": safe_float(info.get("forwardPE")),
                "price_to_book": safe_float(info.get("priceToBook")),
                "return_on_equity": safe_float(info.get("returnOnEquity")),
                "profit_margins": safe_float(info.get("profitMargins")),
                "debt_to_equity": safe_float(info.get("debtToEquity")),
                "market_cap": safe_float(info.get("marketCap"))
            }
        }

        # Return None when Yahoo has no useful analyst information.
        if not any(
            analyst.get(key) is not None
            for key in (
                "consensus",
                "num_analysts",
                "target_mean",
                "target_high",
                "target_low"
            )
        ):
            return None

        return analyst

    except Exception as exc:
        logger.warning(
            "Analyst data unavailable for %s: %s",
            getattr(stock, "ticker", "unknown"),
            type(exc).__name__
        )
        return None


def fetch_company_news(symbol, company_name=None, max_items=10):
    """
    Fetch company-related news from Google News RSS.
    Performs keyword-based sentiment analysis with freshness
    weighting and duplicate headline filtering.
    """

    search_name = company_name or symbol.replace(".NS", "")

    query = quote_plus(f'"{search_name}" stock')
    url = (
        "https://news.google.com/rss/search?"
        f"q={query}&hl=en-IN&gl=IN&ceid=IN:en"
    )

    positive_words = {
        "growth", "profit", "profits", "surge", "gain",
        "gains", "strong", "upgrade", "buy", "beat",
        "record", "bullish", "positive", "rally",
        "rise", "rises", "recovery", "expansion",
        "gaining", "outperform", "exceeds"
    }

    negative_words = {
        "loss", "losses", "fall", "falls", "decline",
        "drop", "drops", "weak", "downgrade", "sell",
        "bearish", "negative", "crash", "fraud",
        "investigation", "debt", "risk", "warning",
        "slump", "miss", "plunge", "cuts"
    }

    try:
        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15
        )
        response.raise_for_status()

        root = ET.fromstring(response.content)
        articles = []
        seen_titles = set()

        now = datetime.now(timezone.utc)

        for item in root.findall("./channel/item"):
            if len(articles) >= max_items:
                break

            title = item.findtext("title", default="").strip()
            link = item.findtext("link", default="").strip()
            pub_date = item.findtext("pubDate", default="").strip()

            source_element = item.find("source")
            publisher = (
                source_element.text.strip()
                if source_element is not None and source_element.text
                else None
            )

            if not title:
                continue

            # Remove exact duplicate headlines.
            normalized_title = " ".join(
                title.lower().split()
            )

            if normalized_title in seen_titles:
                continue

            seen_titles.add(normalized_title)

            # Basic keyword-based sentiment.
            words = set(
                title.lower()
                .replace(",", " ")
                .replace(".", " ")
                .replace(":", " ")
                .replace("!", " ")
                .replace("?", " ")
                .split()
            )

            positive_count = len(words & positive_words)
            negative_count = len(words & negative_words)

            if positive_count > negative_count:
                sentiment = "positive"
            elif negative_count > positive_count:
                sentiment = "negative"
            else:
                sentiment = "neutral"

            published_at = None
            age_hours = None
            freshness_weight = 0.5

            if pub_date:
                try:
                    published_dt = parsedate_to_datetime(pub_date)

                    if published_dt.tzinfo is None:
                        published_dt = published_dt.replace(
                            tzinfo=timezone.utc
                        )

                    published_at = published_dt.isoformat()

                    age_hours = max(
                        0,
                        (now - published_dt).total_seconds() / 3600
                    )

                    # Freshness decreases gradually over time.
                    freshness_weight = max(
                        0.2,
                        2 ** (-age_hours / (24 * 7))
                    )

                except (TypeError, ValueError, OverflowError):
                    pass

            articles.append({
                "title": title,
                "publisher": publisher,
                "published_at": published_at,
                "link": link,
                "sentiment": sentiment,
                "age_hours": round(age_hours, 2)
                if age_hours is not None else None,
                "freshness_weight": round(freshness_weight, 3)
            })

        # Calculate freshness-weighted sentiment.
        weighted_positive = sum(
            article["freshness_weight"]
            for article in articles
            if article["sentiment"] == "positive"
        )

        weighted_negative = sum(
            article["freshness_weight"]
            for article in articles
            if article["sentiment"] == "negative"
        )

        positive = sum(
            1 for article in articles
            if article["sentiment"] == "positive"
        )

        negative = sum(
            1 for article in articles
            if article["sentiment"] == "negative"
        )

        neutral = sum(
            1 for article in articles
            if article["sentiment"] == "neutral"
        )

        total_weight = weighted_positive + weighted_negative

        if total_weight > 0:
            weighted_sentiment = (
                weighted_positive - weighted_negative
            ) / total_weight

            if weighted_sentiment > 0.2:
                overall_sentiment = "positive"
            elif weighted_sentiment < -0.2:
                overall_sentiment = "negative"
            else:
                overall_sentiment = "neutral"
        else:
            overall_sentiment = "neutral"

        return {
            "articles": articles,
            "headline_count": len(articles),
            "positive": positive,
            "negative": negative,
            "neutral": neutral,
            "overall_sentiment": overall_sentiment,
            "weighted_positive": round(weighted_positive, 3),
            "weighted_negative": round(weighted_negative, 3),
            "weighted_sentiment": round(weighted_sentiment, 3)
            if total_weight > 0 else 0,
            "source": "Google News RSS",
            "sentiment_method": "Keyword-based classification with freshness weighting"
        }

    except Exception as exc:
        logger.warning(
            "News unavailable for %s: %s",
            search_name,
            type(exc).__name__
        )

        return {
            "articles": [],
            "headline_count": 0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "overall_sentiment": None,
            "source": "Google News RSS",
            "sentiment_method": "Keyword-based classification with freshness weighting",
            "error": type(exc).__name__
        }
