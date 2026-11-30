
from abc import ABC, abstractmethod
from typing import Any


class ConversationStore(ABC):
    """Common interface for storing and retrieving conversations."""

    @abstractmethod
    def create_conversation(
        self,
        customer_phone: str | None = None
    ) -> str:
        """Create a conversation and return its ID."""
        pass

    @abstractmethod
    def conversation_exists(self, conversation_id: str) -> bool:
        """Check whether a conversation exists."""
        pass

    @abstractmethod
    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> None:
        """Add a user or assistant message."""
        pass

    @abstractmethod
    def get_history(
        self,
        conversation_id: str
    ) -> list[dict[str, str]]:
        """Return conversation messages for Gemini."""
        pass

    @abstractmethod
    def get_conversation(
        self,
        conversation_id: str
    ) -> dict[str, Any] | None:
        """Return the complete conversation."""
        pass

    @abstractmethod
    def get_conversations_by_phone(
        self,
        customer_phone: str
    ) -> list[dict[str, Any]]:
        """Return conversations associated with a phone number."""
        pass

    @abstractmethod
    def update_conversation_title(
        self,
        conversation_id: str,
        title: str
    ) -> None:
        """Update a conversation's title."""
        pass

    @abstractmethod
    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation."""
        pass
