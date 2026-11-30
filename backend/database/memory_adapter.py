
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any
import re

from backend.database.base import ConversationStore


class InMemoryConversationStore(ConversationStore):

    def __init__(self):
        self.conversations: dict[str, dict[str, Any]] = {}

    @staticmethod
    def normalize_phone(phone: str | None) -> str:
        if not phone:
            return ""

        return re.sub(r"\D", "", str(phone))

    def create_conversation(
        self,
        customer_phone: str | None = None
    ) -> str:

        conversation_id = str(uuid4())

        self.conversations[conversation_id] = {
            "conversation_id": conversation_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "active",
            "customer_phone": customer_phone or "",
            "title": "",
            "messages": []
        }

        return conversation_id

    def conversation_exists(self, conversation_id: str) -> bool:
        return conversation_id in self.conversations

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> None:

        if not self.conversation_exists(conversation_id):
            raise ValueError("Conversation not found.")

        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        self.conversations[conversation_id]["messages"].append(message)

    def get_history(
        self,
        conversation_id: str
    ) -> list[dict[str, str]]:

        if not self.conversation_exists(conversation_id):
            return []

        return [
            {
                "role": message["role"],
                "content": message["content"]
            }
            for message in self.conversations[conversation_id]["messages"]
        ]

    def get_conversation(
        self,
        conversation_id: str
    ) -> dict[str, Any] | None:

        return self.conversations.get(conversation_id)

    def get_conversations_by_phone(
        self,
        customer_phone: str
    ) -> list[dict[str, Any]]:

        normalized_phone = self.normalize_phone(customer_phone)

        if not normalized_phone:
            return []

        return [
            {
                "conversation_id": conversation["conversation_id"],
                "created_at": conversation["created_at"],
                "status": conversation["status"],
                "customer_phone": conversation["customer_phone"],
                "title": conversation["title"]
            }
            for conversation in self.conversations.values()
            if self.normalize_phone(
                conversation.get("customer_phone")
            ) == normalized_phone
        ]

    def update_conversation_title(
        self,
        conversation_id: str,
        title: str
    ) -> None:

        if not self.conversation_exists(conversation_id):
            raise ValueError("Conversation not found.")

        self.conversations[conversation_id]["title"] = title

    def delete_conversation(self, conversation_id: str) -> bool:

        if not self.conversation_exists(conversation_id):
            return False

        del self.conversations[conversation_id]
        return True
