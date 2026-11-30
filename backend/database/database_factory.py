
import os
from dotenv import load_dotenv

from backend.database.base import ConversationStore
from backend.database.memory_adapter import InMemoryConversationStore
from backend.database.sheets_adapter import GoogleSheetsConversationStore


def get_conversation_store() -> ConversationStore:
    load_dotenv()

    provider = os.getenv(
        "DATABASE_PROVIDER",
        "memory"
    ).lower()

    if provider == "google_sheets":
        return GoogleSheetsConversationStore()

    elif provider == "memory":
        return InMemoryConversationStore()

    else:
        raise ValueError(
            f"Unsupported database provider: {provider}"
        )
