
import logging

from backend.qualification_extractor import extract_qualification
from backend.database.qualifications_sheets_adapter import (
    GoogleSheetsQualificationStore
)


logger = logging.getLogger(__name__)


class QualificationManager:

    def __init__(self):
        self.store = GoogleSheetsQualificationStore()

    def get_qualification(self, conversation_id):
        return self.store.get_qualification(conversation_id)

    def sync_qualification(self, conversation_id, history):
        """
        Extract information from conversation history and
        update the corresponding qualification record.

        Empty extracted values never overwrite existing data.
        """

        if not history:
            return self.get_qualification(conversation_id)

        extracted = extract_qualification(history)

        logger.info(
            "Extracted qualification data for %s: %s",
            conversation_id,
            extracted
        )

        existing = self.store.get_qualification(conversation_id)

        if existing is None:
            existing = self.store.create_qualification(
                conversation_id
            )

        updates = {}

        for field, value in extracted.items():

            if isinstance(value, str) and value.strip():
                updates[field] = value.strip()

        logger.info(
            "Qualification updates to be saved for %s: %s",
            conversation_id,
            updates
        )

        if not updates:
            logger.warning(
                "No qualification updates found for %s",
                conversation_id
            )
            return existing

        result = self.store.update_qualification(
            conversation_id,
            updates
        )

        logger.info(
            "Qualification update completed for %s",
            conversation_id
        )

        return result


qualification_manager = QualificationManager()
