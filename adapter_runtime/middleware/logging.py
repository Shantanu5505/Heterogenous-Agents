import logging
from datetime import datetime, timezone
from typing import Any

from communication.message_schema import AgentMessage


def get_logger(name: str = "heterogeneous_agents", level: str = "INFO") -> logging.Logger:
    """Create or retrieve a configured logger for the adapter runtime."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    return logger


class LoggingMiddleware:
    """Logs message routing, adapter execution, and protocol events."""

    def __init__(self, level: str = "INFO"):
        self.logger = get_logger(level=level)
        self.events: list[dict[str, Any]] = []

    def log_message(self, direction: str, message: AgentMessage) -> None:
        """Record a sent or received AgentMessage."""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "direction": direction,
            "message_id": message.message_id,
            "sender_id": message.sender_id,
            "receiver_id": message.receiver_id,
            "message_type": message.message_type.value,
            "conversation_id": message.conversation_id,
            "framework": message.metadata.get("framework"),
        }
        self.events.append(entry)
        self.logger.info(
            "%s %s -> %s [%s] (conv=%s)",
            direction,
            message.sender_id,
            message.receiver_id,
            message.message_type.value,
            message.conversation_id,
        )
