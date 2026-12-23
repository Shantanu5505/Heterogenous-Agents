from typing import Any


class BetaPolicy:
    """Payment coordination and negotiation policy for Institution BETA (CrewAI)."""

    def __init__(
        self,
        min_acceptable: float = 40000.0,
        max_acceptable: float = 80000.0,
        supported_currencies: tuple[str, ...] = ("USD",),
    ):
        self.min_acceptable = min_acceptable
        self.max_acceptable = max_acceptable
        self.supported_currencies = supported_currencies

    def evaluate(self, content: dict[str, Any]) -> dict[str, Any]:
        """Evaluate an incoming payment or negotiation proposal."""
        currency = content.get("currency", "USD")
        if currency not in self.supported_currencies:
            return {
                "decision": "reject",
                "reason": f"BETA only supports currencies: {self.supported_currencies}",
            }

        amount = content.get("amount")
        if amount is None:
            return {
                "decision": "reject",
                "reason": "Missing payment amount.",
            }

        amount_val = float(amount)
        if self.min_acceptable <= amount_val <= self.max_acceptable:
            return {
                "decision": "accept",
                "amount": amount_val,
                "currency": currency,
                "reason": "Payment terms accepted by BETA.",
            }
        if amount_val < self.min_acceptable:
            counter = round((amount_val + self.min_acceptable) / 2, 2)
            return {
                "decision": "counter_proposal",
                "amount": counter,
                "currency": currency,
                "reason": f"Amount {amount_val} below BETA minimum {self.min_acceptable}.",
            }
        return {
            "decision": "counter_proposal",
            "amount": self.max_acceptable,
            "currency": currency,
            "reason": f"Amount {amount_val} exceeds BETA ceiling {self.max_acceptable}.",
        }
