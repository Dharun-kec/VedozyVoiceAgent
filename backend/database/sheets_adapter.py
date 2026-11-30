
import os
import re
from uuid import uuid4
from datetime import datetime, timezone
from typing import Any

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials

from backend.database.base import ConversationStore


class GoogleSheetsConversationStore(ConversationStore):

    def __init__(self):
        load_dotenv()

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive"
        ]

        credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE")
        spreadsheet_id = os.getenv("GOOGLE_SHEET_ID")

        if not credentials_file or not spreadsheet_id:
            raise ValueError("Google Sheets configuration missing.")

        credentials = Credentials.from_service_account_file(
            credentials_file,
            scopes=scopes
        )

        client = gspread.authorize(credentials)
        self.spreadsheet = client.open_by_key(spreadsheet_id)

        self.conversations_sheet = self.spreadsheet.worksheet(
            "Conversations"
        )

        self.messages_sheet = self.spreadsheet.worksheet(
            "Messages"
        )

    @staticmethod
    def normalize_phone(phone: str | None) -> str:
        if not phone:
            return ""

        return re.sub(r"\D", "", str(phone))

    @staticmethod
    def make_fallback_title(message: str) -> str:
        """Create a readable title from the first customer message."""

        if not message:
            return "New conversation"

        title = " ".join(message.strip().split())

        if len(title) > 60:
            title = title[:57].rsplit(" ", 1)[0] + "..."

        return title or "New conversation"

    def get_fallback_title(self, conversation_id: str) -> str:
        """Use the first customer message when no title is saved."""

        history = self.get_history(conversation_id)

        for message in history:
            if message.get("role") == "user":
                return self.make_fallback_title(
                    message.get("content", "")
                )

        return "New conversation"

    def create_conversation(
        self,
        customer_phone: str | None = None
    ) -> str:

        conversation_id = str(uuid4())
        created_at = datetime.now(timezone.utc).isoformat()

        self.conversations_sheet.append_row(
            [
                conversation_id,
                created_at,
                "active",
                customer_phone or "",
                ""
            ],
            value_input_option="RAW"
        )

        return conversation_id

    def conversation_exists(self, conversation_id: str) -> bool:
        records = self.conversations_sheet.get_all_records()

        return any(
            str(record.get("conversation_id")) == conversation_id
            for record in records
        )

    def get_conversations_by_phone(
        self,
        customer_phone: str
    ) -> list[dict[str, Any]]:

        normalized_phone = self.normalize_phone(customer_phone)

        if not normalized_phone:
            return []

        records = self.conversations_sheet.get_all_records()

        matching_conversations = []

        for record in records:
            stored_phone = self.normalize_phone(
                record.get("customer_phone", "")
            )

            if stored_phone == normalized_phone:
                conversation_id = str(
                    record.get("conversation_id", "")
                )

                saved_title = str(record.get("title", "")).strip()

                matching_conversations.append({
                    "conversation_id": conversation_id,
                    "created_at": record.get("created_at", ""),
                    "status": record.get("status", ""),
                    "customer_phone": record.get("customer_phone", ""),
                    "title": (
                        saved_title
                        or self.get_fallback_title(conversation_id)
                    )
                })

        return matching_conversations

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> None:

        if not self.conversation_exists(conversation_id):
            raise ValueError("Conversation not found.")

        timestamp = datetime.now(timezone.utc).isoformat()

        self.messages_sheet.append_row(
            [conversation_id, role, content, timestamp],
            value_input_option="RAW"
        )

    def get_history(
        self,
        conversation_id: str
    ) -> list[dict[str, str]]:

        records = self.messages_sheet.get_all_records()

        return [
            {
                "role": str(record["role"]),
                "content": str(record["content"])
            }
            for record in records
            if str(record["conversation_id"]) == conversation_id
        ]

    def get_conversation(
        self,
        conversation_id: str
    ) -> dict[str, Any] | None:

        conversations = self.conversations_sheet.get_all_records()

        conversation = next(
            (
                record for record in conversations
                if str(record["conversation_id"]) == conversation_id
            ),
            None
        )

        if conversation is None:
            return None

        saved_title = str(conversation.get("title", "")).strip()

        return {
            "conversation_id": conversation_id,
            "created_at": conversation.get("created_at", ""),
            "status": conversation.get("status", ""),
            "customer_phone": conversation.get("customer_phone", ""),
            "title": (
                saved_title
                or self.get_fallback_title(conversation_id)
            ),
            "messages": self.get_history(conversation_id)
        }

    def update_conversation_title(
        self,
        conversation_id: str,
        title: str
    ) -> None:

        if not self.conversation_exists(conversation_id):
            raise ValueError("Conversation not found.")

        cleaned_title = " ".join(title.strip().split())

        if not cleaned_title:
            raise ValueError("Conversation title cannot be empty.")

        conversation_cell = self.conversations_sheet.find(
            conversation_id,
            in_column=1
        )

        if conversation_cell is None:
            raise ValueError("Conversation not found.")

        # Column E is the title column.
        self.conversations_sheet.update_cell(
            conversation_cell.row,
            5,
            cleaned_title
        )

    def delete_conversation(self, conversation_id: str) -> bool:

        if not self.conversation_exists(conversation_id):
            return False

        # Delete matching messages, starting from the bottom.
        message_rows = self.messages_sheet.get_all_values()

        for row_number in range(len(message_rows), 1, -1):
            if (
                len(message_rows[row_number - 1]) > 0
                and message_rows[row_number - 1][0] == conversation_id
            ):
                self.messages_sheet.delete_rows(row_number)

        # Delete the conversation record.
        conversation_rows = self.conversations_sheet.get_all_values()

        for row_number in range(len(conversation_rows), 1, -1):
            if (
                len(conversation_rows[row_number - 1]) > 0
                and conversation_rows[row_number - 1][0] == conversation_id
            ):
                self.conversations_sheet.delete_rows(row_number)

        return True
