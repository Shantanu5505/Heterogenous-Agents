import asyncio
import base64
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from negotiation_arena.arena_server import NegotiationArenaServer
from negotiation_arena.arena_service import NegotiationArenaService
from negotiation_arena.pdf_parser import build_simple_pdf, extract_text_from_pdf_bytes, parse_policy_constraints


def test_pdf_parsing_and_constraint_extraction():
    pdf_bytes = build_simple_pdf([
        "Custom Beta Policy",
        "min_acceptable: 42000 USD",
        "max_acceptable: 75000 USD",
        "supported_currencies: USD",
    ])
    text = extract_text_from_pdf_bytes(pdf_bytes)
    parsed = parse_policy_constraints(text, "BETA")
    assert parsed["min_amount"] == 42000.0
    assert parsed["max_amount"] == 75000.0
    assert parsed["supported_currencies"] == ["USD"]


def test_autonomous_negotiation_with_pdf_constraints_mock():
    service = NegotiationArenaService(use_gemini=False)
    result = asyncio.run(service.run_autonomous_negotiation(initial_amount=30000.0, currency="USD"))
    assert result["final_status"] == "acceptance"
    assert set(result["participants"]) == {"ALPHA", "BETA", "GAMMA"}
    assert result["transcript"][-1]["sender_id"] == "GAMMA"
    assert result["transcript"][-1]["content"]["verified"] is True


def test_arena_server_endpoints_and_pdf_upload():
    service = NegotiationArenaService(use_gemini=False)
    server = NegotiationArenaServer(service=service)

    status_code, status_data = asyncio.run(server.dispatch("GET", "/api/arena/status"))
    assert status_code == 200
    assert "ALPHA" in status_data["constraints"]

    custom_gamma_pdf = build_simple_pdf([
        "Gamma Strict Policy",
        "required_fields: amount, currency",
        "max_verified_amount: 32000 USD",
    ])
    b64_gamma = base64.b64encode(custom_gamma_pdf).decode("ascii")
    up_code, up_data = asyncio.run(server.dispatch("POST", "/api/arena/upload-pdfs", {"GAMMA": b64_gamma}))
    assert up_code == 200
    assert up_data["constraints"]["GAMMA"]["max_amount"] == 32000.0

    # 30000 -> BETA counters 35000 -> ALPHA accepts 35000 -> GAMMA (ceiling 32000) rejects!
    run_code, run_data = asyncio.run(server.dispatch("POST", "/api/arena/run", {"amount": 30000, "currency": "USD"}))
    assert run_code == 200
    assert run_data["final_status"] == "rejection"
    assert run_data["transcript"][-1]["sender_id"] == "GAMMA"
    assert run_data["transcript"][-1]["content"]["verified"] is False
