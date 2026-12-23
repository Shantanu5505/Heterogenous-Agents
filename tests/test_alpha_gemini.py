import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from models.gemini_model import GeminiModel
from agents.institution_alpha.agent import AlphaLangGraphAgent

# Initialize Gemini
gemini = GeminiModel()

# Give Gemini to ALPHA
alpha = AlphaLangGraphAgent(model=gemini)

# Execute ALPHA
result = alpha.invoke({
    "payload": {
        "amount": 30000,
        "currency": "USD"
    }
})

print("Agent:", result["response"]["agent"])
print("Decision:", result["decision"])
print("Summary:", result["response"]["summary"])
