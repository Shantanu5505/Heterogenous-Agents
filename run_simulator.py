import uvicorn

from adapter_runtime.transport.api_server import APIServer
from agents.institution_alpha.agent import AlphaLangGraphAgent, create_alpha_bridge
from agents.institution_beta.agent import BetaCrewAIAgent, create_beta_bridge
from agents.institution_gamma.agent import GammaAutoGenAgent, create_gamma_bridge
from communication.communication_manager import CommunicationManager
from config.settings import default_settings
from models.gemini_model import GeminiModel


def create_app() -> APIServer:
    """Build the live APIServer with ALPHA, BETA, and GAMMA wired to GeminiModel."""
    gemini = GeminiModel()
    comm = CommunicationManager()
    comm.register_agent(AlphaLangGraphAgent.get_card(), create_alpha_bridge(model=gemini))
    comm.register_agent(BetaCrewAIAgent.get_card(), create_beta_bridge(model=gemini))
    comm.register_agent(GammaAutoGenAgent.get_card(), create_gamma_bridge(model=gemini))
    return APIServer(communication_manager=comm)


app = create_app()


if __name__ == "__main__":
    uvicorn.run(app, host=default_settings.host, port=default_settings.port)
