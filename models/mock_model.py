from typing import Any


class MockModel:
    """Deterministic mock model for offline testing and agent decision simulation."""

    def __init__(self, model_name: str = "mock-heterogeneous-v1"):
        self.model_name = model_name

    def generate(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Return a deterministic text response for a given prompt and context."""
        ctx = context or {}
        action = ctx.get("action", "acknowledge")
        return f"[{self.model_name}] Processed '{action}': {prompt}"

    def evaluate_proposal(
        self,
        amount: float,
        min_acceptable: float,
        max_acceptable: float,
    ) -> dict[str, Any]:
        """Evaluate a numeric proposal against acceptable bounds."""
        if min_acceptable <= amount <= max_acceptable:
            return {
                "decision": "accept",
                "approved_amount": amount,
                "reason": "Proposal falls within acceptable policy bounds.",
            }
        if amount < min_acceptable:
            counter = round((amount + min_acceptable) / 2, 2)
            return {
                "decision": "counter_proposal",
                "suggested_amount": counter,
                "reason": f"Amount {amount} is below minimum acceptable {min_acceptable}.",
            }
        counter = round((amount + max_acceptable) / 2, 2)
        return {
            "decision": "counter_proposal",
            "suggested_amount": counter,
            "reason": f"Amount {amount} exceeds maximum acceptable {max_acceptable}.",
        }
