from pathlib import Path
from typing import Any
from uuid import uuid4

from agents.institution_alpha.agent import AlphaLangGraphAgent, create_alpha_bridge
from agents.institution_beta.agent import BetaCrewAIAgent, create_beta_bridge
from agents.institution_gamma.agent import GammaAutoGenAgent, create_gamma_bridge
from communication.communication_manager import CommunicationManager
from communication.message_schema import AgentMessage, MessageType
from models.gemini_model import GeminiModel
from models.mock_model import MockModel
from negotiation_arena.pdf_parser import (
    ensure_sample_pdfs,
    extract_text_from_pdf_bytes,
    parse_policy_constraints,
)
from policies.alpha_policy import AlphaPolicy
from policies.beta_policy import BetaPolicy
from policies.gamma_policy import GammaPolicy

POLICIES_DIR = Path(__file__).resolve().parent / "policies"


class NegotiationArenaService:
    """Isolated orchestration layer reusing existing HETEROGENEOUS-AGENTS public interfaces."""

    def __init__(self, use_gemini: bool = True):
        self.use_gemini = use_gemini
        self.constraints: dict[str, dict[str, Any]] = {}
        self.load_default_pdfs()

    def load_default_pdfs(self) -> dict[str, dict[str, Any]]:
        """Load and parse the sample organization policy PDFs for ALPHA, BETA, and GAMMA."""
        pdf_paths = ensure_sample_pdfs(POLICIES_DIR)
        for agent_id, path in pdf_paths.items():
            text = extract_text_from_pdf_bytes(path.read_bytes())
            self.constraints[agent_id] = parse_policy_constraints(text, agent_id)
        return dict(self.constraints)

    def load_pdf_bytes(self, agent_id: str, pdf_bytes: bytes) -> dict[str, Any]:
        """Parse an uploaded organization PDF for a specific agent."""
        key = agent_id.upper()
        if key not in {"ALPHA", "BETA", "GAMMA"}:
            raise ValueError(f"Unsupported agent_id: {agent_id}")
        text = extract_text_from_pdf_bytes(pdf_bytes)
        if not text:
            raise ValueError(f"Could not extract readable text from {key} PDF")
        parsed = parse_policy_constraints(text, key)
        self.constraints[key] = parsed
        return parsed

    def _build_policies(self) -> tuple[AlphaPolicy, BetaPolicy, GammaPolicy]:
        a_cfg = self.constraints.get("ALPHA", {})
        b_cfg = self.constraints.get("BETA", {})
        g_cfg = self.constraints.get("GAMMA", {})

        alpha_policy = AlphaPolicy(
            min_budget=float(a_cfg.get("min_amount", 10000.0)),
            max_budget=float(a_cfg.get("max_amount", 60000.0)),
            supported_currencies=tuple(a_cfg.get("supported_currencies", ["USD", "EUR"])),
        )
        beta_policy = BetaPolicy(
            min_acceptable=float(b_cfg.get("min_amount", 40000.0)),
            max_acceptable=float(b_cfg.get("max_amount", 80000.0)),
            supported_currencies=tuple(b_cfg.get("supported_currencies", ["USD"])),
        )
        gamma_policy = GammaPolicy(
            required_fields=tuple(g_cfg.get("required_fields", ["amount", "currency"])),
            max_verified_amount=float(g_cfg.get("max_amount", 100000.0)),
        )
        return alpha_policy, beta_policy, gamma_policy

    async def run_autonomous_negotiation(
        self,
        initial_amount: float = 30000.0,
        currency: str = "USD",
        max_rounds: int = 6,
    ) -> dict[str, Any]:
        """Run 3-robot autonomous negotiation through the existing CommunicationManager."""
        alpha_policy, beta_policy, gamma_policy = self._build_policies()
        model = GeminiModel() if self.use_gemini else MockModel("arena-offline-mock")

        comm = CommunicationManager()
        comm.register_agent(AlphaLangGraphAgent.get_card(), create_alpha_bridge(policy=alpha_policy, model=model))
        comm.register_agent(BetaCrewAIAgent.get_card(), create_beta_bridge(policy=beta_policy, model=model))
        comm.register_agent(GammaAutoGenAgent.get_card(), create_gamma_bridge(policy=gamma_policy, model=model))

        conv_id = f"ARENA_{uuid4().hex[:8]}"
        initial_msg = AgentMessage(
            message_id=f"ARENA_INIT_{uuid4().hex[:8]}",
            sender_id="ALPHA",
            receiver_id="BETA",
            message_type=MessageType.PROPOSAL,
            content={
                "amount": float(initial_amount),
                "currency": currency.upper(),
                "text": f"Autonomous proposal of {initial_amount:g} {currency.upper()} under ALPHA PDF constraints.",
            },
            conversation_id=conv_id,
            metadata={"source": "negotiation_arena"},
        )

        transcript = await comm.run_negotiation(initial_msg, max_rounds=max_rounds)
        ctx = comm.get_context(conv_id)

        return {
            "conversation_id": conv_id,
            "model_mode": "GeminiModel" if self.use_gemini else "MockModel",
            "constraints": dict(self.constraints),
            "transcript": [m.model_dump(mode="json") for m in transcript],
            "final_status": transcript[-1].message_type.value if transcript else "none",
            "participants": ctx.participants if ctx else [],
            "events": list(comm.logging_middleware.events),
        }
