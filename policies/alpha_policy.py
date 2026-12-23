from typing import Any


class AlphaPolicy:
    """Negotiation and financial analysis policy for Institution ALPHA (LangGraph)."""

    def __init__(
        self,
        min_budget: float = 10000.0,
        max_budget: float = 60000.0,
        supported_currencies: tuple[str, ...] = ("USD", "EUR"),
    ):
        self.min_budget = min_budget
        self.max_budget = max_budget
        self.supported_currencies = supported_currencies

    def evaluate(self, content: dict[str, Any]) -> dict[str, Any]:
        """Evaluate an incoming financial proposal or counter-proposal."""
        currency = content.get("currency", "USD")
        if currency not in self.supported_currencies:
            return {
                "decision": "reject",
                "reason": f"Unsupported currency: {currency}",
            }

        amount = content.get("amount")
        if amount is None:
            return {
                "decision": "information",
                "reason": "No amount specified in proposal.",
            }

        amount_val = float(amount)
        if amount_val <= self.max_budget and amount_val >= self.min_budget:
            return {
                "decision": "accept",
                "amount": amount_val,
                "currency": currency,
                "reason": "Within ALPHA budget bounds.",
            }
        if amount_val > self.max_budget:
            return {
                "decision": "counter_proposal",
                "amount": self.max_budget,
                "currency": currency,
                "reason": f"Requested {amount_val} exceeds ALPHA max budget {self.max_budget}.",
            }
        return {
            "decision": "counter_proposal",
            "amount": self.min_budget,
            "currency": currency,
            "reason": f"Amount {amount_val} is below ALPHA min budget {self.min_budget}.",
        }
