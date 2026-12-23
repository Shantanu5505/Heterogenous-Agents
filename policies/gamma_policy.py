from typing import Any


class GammaPolicy:
    """Evidence verification and compliance policy for Institution GAMMA (AutoGen)."""

    def __init__(
        self,
        required_fields: tuple[str, ...] = ("amount", "currency"),
        max_verified_amount: float = 100000.0,
    ):
        self.required_fields = required_fields
        self.max_verified_amount = max_verified_amount

    def verify(self, content: dict[str, Any]) -> dict[str, Any]:
        """Verify evidence/compliance fields in a message payload."""
        missing = [field for field in self.required_fields if field not in content]
        if missing:
            return {
                "verified": False,
                "decision": "reject",
                "reason": f"Missing required fields: {', '.join(missing)}",
            }

        amount = float(content["amount"])
        if amount <= 0 or amount > self.max_verified_amount:
            return {
                "verified": False,
                "decision": "reject",
                "reason": f"Amount {amount} outside verifiable limit (0, {self.max_verified_amount}].",
            }

        return {
            "verified": True,
            "decision": "accept",
            "amount": amount,
            "currency": content["currency"],
            "reason": "Evidence and compliance checks passed.",
        }
