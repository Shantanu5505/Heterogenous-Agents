import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from models.gemini_model import GeminiModel
from agents.institution_gamma.agent import GammaAutoGenAgent

gemini = GeminiModel()
gamma = GammaAutoGenAgent(model=gemini)

result = gamma.generate_reply(
    messages=[
        {
            "role": "user",
            "name": "BETA",
            "content": {
                "amount": 35000,
                "currency": "USD",
            },
        }
    ]
)

print("Agent:", result["content"]["agent"])
print("Framework:", gamma.framework)
print("Decision:", result["decision"])
print("Message Type:", result["message_type"])
print("Verified:", result["content"]["verified"])
print("Summary:", result["content"]["summary"])
