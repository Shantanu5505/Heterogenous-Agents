
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from models.gemini_model import GeminiModel
from agents.institution_beta.agent import BetaCrewAIAgent

gemini = GeminiModel()
beta = BetaCrewAIAgent(model=gemini)

result = beta.kickoff({
    "payload": {
        "amount": 30000,
        "currency": "USD"
    },
    "message_type": "proposal"
})

print("Agent:", beta.agent_id)
print("Decision:", result["decision"])
print("Message Type:", result["message_type"])
print("Output:", result["output"])
