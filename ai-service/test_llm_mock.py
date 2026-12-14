
import os
from unittest.mock import patch

import llm


mock_responses = [
    {
        "score": 80,
        "reasons": [
            "Positive analyst outlook.",
            "Strong available fundamentals."
        ]
    },
    {
        "score": 35,
        "reasons": [
            "Some short-term price weakness."
        ]
    },
    {
        "verdict": "BUY",
        "confidence": 7,
        "rationale": "Positive evidence outweighs the identified risks.",
        "key_catalyst": "Positive analyst outlook."
    }
]

evidence = {
    "symbol": "INFY",
    "name": "Infosys",
    "price": {"live": 1500},
    "technicals": {},
    "analyst": {},
    "news": {},
    "data_gaps": []
}

baseline = {
    "scores": {
        "Technician": {"score": 65},
        "Fundamentalist": {"score": 70},
        "Newsdesk": {"score": 60}
    },
    "verdict": {
        "verdict": "WATCH",
        "confidence": 5
    }
}

with patch.dict(os.environ, {"LLM_PROVIDER": "openai"}):
    with patch(
        "llm._call_openai",
        side_effect=mock_responses
    ) as mocked_call:

        result = llm.analyze_debate(evidence, baseline)

        assert mocked_call.call_count == 3
        assert result is not None

        assert result["scores"]["Bull"]["score"] == 80
        assert result["scores"]["Bear"]["score"] == 35

        assert result["verdict"]["verdict"] == "BUY"
        assert result["verdict"]["confidence"] == 7

        assert result["scores"]["Technician"]["score"] == 65

        print("SUCCESS: All three agents executed.")
        print("Bull score:", result["scores"]["Bull"]["score"])
        print("Bear score:", result["scores"]["Bear"]["score"])
        print("Judge verdict:", result["verdict"]["verdict"])
        print("Confidence:", result["verdict"]["confidence"])
        print("LLM calls:", mocked_call.call_count)

