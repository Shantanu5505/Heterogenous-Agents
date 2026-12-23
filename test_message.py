
from communication.message_schema import AgentMessage, MessageType

message = AgentMessage(
    message_id="MSG001",
    sender_id="ALPHA",
    receiver_id="BETA",
    message_type=MessageType.PROPOSAL,
    content={
        "amount": 50000,
        "currency": "USD"
    },
    conversation_id="CONV001"
)

print(message.model_dump_json(indent=4))

