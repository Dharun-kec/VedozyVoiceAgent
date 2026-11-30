
import os
from datetime import datetime, timezone

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials


class GoogleSheetsQualificationStore:

    HEADERS = [
        "conversation_id",
        "updated_at",
        "name",
        "phone",
        "company",
        "industry",
        "products",
        "target_customers",
        "current_acquisition_methods",
        "business_challenges",
        "desired_outcomes",
        "recommended_services",
        "contact_consent",
        "phone_consent",
        "whatsapp_consent",
        "qualification_status",
        "lead_id"
    ]

    CONSENT_VALUES = {
        "Pending",
        "Granted",
        "Declined",
        "Withdrawn"
    }

    ALLOWED_FIELDS = set(HEADERS) - {
        "conversation_id",
        "updated_at"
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

        self.worksheet = spreadsheet.worksheet("Qualifications")

        existing_headers = self.worksheet.row_values(1)

        if existing_headers != self.HEADERS:
            raise ValueError(
                "Qualifications worksheet headers do not match. "
                "Expected: " + ", ".join(self.HEADERS)
            )

    def get_qualification(self, conversation_id):
        cell = self.worksheet.find(
            conversation_id,
            in_column=1
        )

        if cell is None:
            return None

        values = self.worksheet.row_values(cell.row)

        record = dict(zip(self.HEADERS, values))

        for field in self.HEADERS:
            record.setdefault(field, "")

        return record

    def create_qualification(self, conversation_id):
        existing = self.get_qualification(conversation_id)

        if existing:
            return existing

        updated_at = datetime.now(
            timezone.utc
        ).isoformat()

        row = [
            conversation_id,
            updated_at
        ] + [""] * (len(self.HEADERS) - 2)

        self.worksheet.append_row(
            row,
            value_input_option="RAW"
        )

        return dict(zip(self.HEADERS, row))

    def update_qualification(self, conversation_id, updates):
        invalid_fields = (
            set(updates.keys()) - self.ALLOWED_FIELDS
        )

        if invalid_fields:
            raise ValueError(
                f"Invalid qualification fields: {invalid_fields}"
            )

        if not updates:
            raise ValueError("No updates provided.")

        # Validate consent values before writing.
        consent_fields = {
            "contact_consent",
            "phone_consent",
            "whatsapp_consent"
        }

        for field in consent_fields:
            if field in updates:
                value = updates[field]

                if value not in self.CONSENT_VALUES:
                    raise ValueError(
                        f"Invalid value for {field}. "
                        f"Allowed values: {self.CONSENT_VALUES}"
                    )

        record = self.get_qualification(conversation_id)

        if record is None:
            self.create_qualification(conversation_id)

        cell = self.worksheet.find(
            conversation_id,
            in_column=1
        )

        if cell is None:
            raise RuntimeError(
                "Could not find qualification record after creation."
            )

        updated_at = datetime.now(
            timezone.utc
        ).isoformat()

        self.worksheet.update_cell(
            cell.row,
            2,
            updated_at
        )

        for field, value in updates.items():
            column = self.HEADERS.index(field) + 1

            self.worksheet.update_cell(
                cell.row,
                column,
                value
            )

        return self.get_qualification(conversation_id)
