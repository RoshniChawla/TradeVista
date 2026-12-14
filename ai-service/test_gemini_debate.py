
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / ".env")

from llm import analyze_debate

# Small synthetic test evidence. No real stock recommendation.
evidence = {
    "symbol": "TEST",
    "name": "TradeVista Test Company",
    "cap_segment": "large-cap",
    "sector": "Technology",
    "price": {
        "live": 100,
        "day_change_pct": 2.5
    },
    "range_52w": {},
    "technicals": {
        "trend": "upward",
        "momentum_pct": 4.0
    },
    "analyst": {},
    "news": {
        "sentiment": "positive",
        "positive": 3,
        "negative": 1
    },
    "data_gaps": []
}

baseline = {
    "scores": {
        "Bull": {"score": 65, "reasons": ["Positive momentum"]},
        "Bear": {"score": 30, "reasons": ["Limited evidence"]}
    },
    "verdict": {
        "verdict": "WATCH",
        "confidence": 5
    }
}

print("Starting Gemini Bull-Bear-Judge test...")

result = analyze_debate(evidence, baseline)

if result is None:
    print("TEST FAILED: Rule-based fallback was used.")
else:
    print("\nTEST SUCCESSFUL")
    print("Bull:", result["scores"]["Bull"])
    print("Bear:", result["scores"]["Bear"])
    print("Judge:", result["verdict"])
