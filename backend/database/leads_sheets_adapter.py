
import os
import uuid
from datetime import datetime, timezone

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials


class GoogleSheetsLeadStore:

    HEADERS = [
        "lead_id",
        "name",
        "phone",
        "company",
        "industry",
        "lead_source",
        "status",
        "notes",
        "created_at",
        "conversation_id"
    ]

    ALLOWED_UPDATE_FIELDS = {
        "name",
        "phone",
        "company",
        "industry",
        "lead_source",
        "status",
        "notes"
    }

    def __init__(self):
        load_dotenv()

        credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE")
        spreadsheet_id = os.getenv("GOOGLE_SHEET_ID")

        if not credentials_file or not spreadsheet_id:
            raise ValueError(
                "Google Sheets configuration missing in .env"
            )

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive"
        ]

        credentials = Credentials.from_service_account_file(
            credentials_file,
            scopes=scopes
        )

        client = gspread.authorize(credentials)

        spreadsheet = client.open_by_key(spreadsheet_id)
        self.worksheet = spreadsheet.worksheet("Leads")

        existing_headers = self.worksheet.row_values(1)

        if existing_headers != self.HEADERS:
            raise ValueError(
                "Leads worksheet headers do not match expected headers. "
                f"Expected: {self.HEADERS}. "
                f"Found: {existing_headers}"
            )

    @staticmethod
    def _normalise_row(row):
        values = row + [""] * (
            len(GoogleSheetsLeadStore.HEADERS) - len(row)
        )

        return dict(zip(GoogleSheetsLeadStore.HEADERS, values))

    def get_lead_by_conversation_id(self, conversation_id):
        if not conversation_id:
            return None

        cell = self.worksheet.find(
            conversation_id,
            in_column=10
        )

        if cell is None:
            return None

        values = self.worksheet.row_values(cell.row)

        return self._normalise_row(values)

    def create_lead(
        self,
        name,
        phone="",
        company="",
        industry="",
        lead_source="Website Chat",
        status="Qualified",
        notes="",
        conversation_id=""
    ):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Lead name is required.")

        if not isinstance(conversation_id, str):
            raise ValueError("Invalid conversation ID.")

        # Avoid duplicate leads for the same conversation.
        if conversation_id.strip():
            existing_lead = self.get_lead_by_conversation_id(
                conversation_id.strip()
            )

            if existing_lead:
                return existing_lead

        lead_id = str(uuid.uuid4())

        created_at = datetime.now(
            timezone.utc
        ).isoformat()

        row = [
            lead_id,
            name.strip(),
            phone.strip() if isinstance(phone, str) else "",
            company.strip() if isinstance(company, str) else "",
            industry.strip() if isinstance(industry, str) else "",
            lead_source,
            status,
            notes,
            created_at,
            conversation_id.strip()
        ]

        self.worksheet.append_row(
            row,
            value_input_option="RAW"
        )

        return self._normalise_row(row)

    def get_lead(self, lead_id):
        cell = self.worksheet.find(
            lead_id,
            in_column=1
        )

        if cell is None:
            return None

        values = self.worksheet.row_values(cell.row)

        return self._normalise_row(values)

    def list_leads(self):
        return self.worksheet.get_all_records()

    def update_lead(self, lead_id, updates):
        invalid_fields = (
            set(updates.keys()) - self.ALLOWED_UPDATE_FIELDS
        )

        if invalid_fields:
            raise ValueError(
                f"Invalid lead fields: {invalid_fields}"
            )

        if not updates:
            raise ValueError("No updates provided.")

        cell = self.worksheet.find(
            lead_id,
            in_column=1
        )

        if cell is None:
            return False

        for field, value in updates.items():
            column = self.HEADERS.index(field) + 1

            self.worksheet.update_cell(
                cell.row,
                column,
                value
            )

        return True
