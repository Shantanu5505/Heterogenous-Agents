# HETEROGENEOUS-AGENTS

Interoperability runtime and Universal Adapter architecture enabling heterogeneous AI agents built with different frameworks to communicate and negotiate using canonical messages, A2A, and MCP.

## Agents & Frameworks

- **ALPHA (`Alpha Institution`)**: Built with **LangGraph** (`agents/institution_alpha/agent.py`, `policies/alpha_policy.py`), adapted via `LangGraphAdapter`. Supports compiled `langgraph.graph.StateGraph` instances, `GeminiModel`, and `MockModel`.
- **BETA (`Beta Institution`)**: Built with **CrewAI** (`agents/institution_beta/agent.py`, `policies/beta_policy.py`), adapted via `CrewAIAdapter`. Defaults to `GeminiModel` and supports `MockModel`.
- **GAMMA (`Gamma Institution`)**: Built with **AutoGen** (`agents/institution_gamma/agent.py`, `policies/gamma_policy.py`), adapted via `AutoGenAdapter`. Defaults to `GeminiModel` and supports `autogen-agentchat` (`on_messages`), classic `generate_reply`, and `MockModel`.

## Architecture

- **Message Schema** (`communication/message_schema.py`): `AgentMessage` and `MessageType` (`PROPOSAL`, `RESPONSE`, `COUNTER_PROPOSAL`, `ACCEPTANCE`, `REJECTION`, `INFORMATION`).
- **Universal Adapters** (`adapter_runtime/frameworks/`, re-exported in `adapters/`): `BaseFrameworkAdapter`, `LangGraphAdapter`, `CrewAIAdapter`, `AutoGenAdapter`.
- **Core Runtime** (`adapter_runtime/core/`):
  - `AgentBridge`: Wraps a framework adapter with lifecycle state (`initialized`, `ready`, `offline`) and capability discovery.
  - `AgentRuntime`: Registers bridges and routes `AgentMessage` instances.
  - `AgentContext` & `ContextManager`: Tracks conversation history and participants, with optional JSON file persistence (`persist_path`).
  - `LifecycleManager`: Manages agent activation, deactivation, and health checks.
- **Agent Registry** (`adapter_runtime/registry/`): `AgentCard` and `AgentRegistry` for registration, lookup, and capability discovery, with optional JSON file persistence (`persist_path`).
- **Communication Manager** (`communication/communication_manager.py`): Coordinates registry, runtime routing, lifecycle, logging, and three-agent negotiation (`run_negotiation`, including independent `GAMMA` verification).
- **Protocols & Transport** (`adapter_runtime/protocols/`, `adapter_runtime/transport/`, `adapter_runtime/middleware/`):
  - `A2AServer` & `A2AClient`: Agent-to-Agent discovery and task/message dispatch, with optional JSON task-state persistence (`persist_path`).
  - `MCPClient`: Model Context Protocol tool invocation and resource reads.
  - `APIServer` & `HTTPClient`: ASGI server (compatible with `uvicorn`) and async HTTP JSON client, with `AuthMiddleware` and `LoggingMiddleware`.
- **Models & Config** (`models/gemini_model.py`, `models/mock_model.py`, `config/settings.py`):
  - `GeminiModel`: Loads `GEMINI_API_KEY` from `.env` (never committed; excluded via `.gitignore`), defaults to `gemini-3.5-flash-lite` (configurable via `GEMINI_MODEL`), and retries transient `503 UNAVAILABLE` responses.
  - `MockModel`: Deterministic offline model for tests without external API calls.

## Environment Setup

1. Install dependencies from `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```
2. Configure `.env` in the project root (excluded from Git via `.gitignore`):
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

## Running Tests

Run individual real Gemini agent tests:

```bash
python tests/test_alpha_gemini.py
python tests/test_beta_gemini.py
python tests/test_gamma_gemini.py
```

Run the `pytest` integration suite:

```bash
pytest -v
```

Run the standalone verification scripts:

```bash
python test_message.py
python tests/test_agent_bridge.py
python tests/test_registry.py
python tests/test_runtime.py
```

## Real Gemini vs. MockModel & Current Limitations

- **Real Gemini API**: `GeminiModel` calls the live Google GenAI API (`gemini-3.5-flash-lite`), while deterministic policy rules (`AlphaPolicy`, `BetaPolicy`, `GammaPolicy`) govern accept/counter/reject decisions.
- **MockModel**: `AlphaLangGraphAgent` defaults to `MockModel` unless `GeminiModel()` is passed; `BetaCrewAIAgent` and `GammaAutoGenAgent` default to `GeminiModel()` and accept `MockModel(...)` when offline execution is desired.
- **Framework SDKs**: `langgraph` and `autogen-agentchat` SDK execution are verified; `crewai` SDK is not installed locally (BETA uses the CrewAI-style `kickoff` interface).
- **Persistence**: Optional JSON file persistence is local single-process storage, not a production database.
