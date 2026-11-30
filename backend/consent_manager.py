
import logging
import re

logger = logging.getLogger(__name__)

GRANTED = "Granted"
DECLINED = "Declined"
WITHDRAWN = "Withdrawn"


class ConsentManager:

    def __init__(self, qualification_store):
        self.store = qualification_store

    @staticmethod
    def normalise(text):
        text = text.lower().strip()

        replacements = {
            r"\bdont\b": "don't",
            r"\bdoesnt\b": "doesn't",
            r"\bcant\b": "can't",
            r"\bwont\b": "won't",
            r"\bdidnt\b": "didn't",
        }

        for pattern, replacement in replacements.items():
            text = re.sub(pattern, replacement, text)

        return re.sub(r"\s+", " ", text)

    @staticmethod
    def get_latest_customer_context(history):
        for index in range(len(history) - 1, -1, -1):
            message = history[index]

            if str(message.get("role", "")).lower() != "user":
                continue

            customer_text = message.get("content", "")

            if not isinstance(customer_text, str):
                continue

            preceding_assistant = ""

            for previous_index in range(index - 1, -1, -1):
                previous = history[previous_index]

                if str(previous.get("role", "")).lower() == "assistant":
                    preceding_assistant = previous.get("content", "")
                    break

            if not isinstance(preceding_assistant, str):
                preceding_assistant = ""

            return customer_text.strip(), preceding_assistant.strip()

        return "", ""

    @staticmethod
    def detect_requested_channels(assistant_message):
        text = ConsentManager.normalise(assistant_message)

        permission_patterns = [
            r"\bmay we\b",
            r"\bcan we\b",
            r"\bwould you allow\b",
            r"\bdo you consent\b",
            r"\bdo you agree\b",
            r"\bis it okay\b",
            r"\bis it alright\b",
            r"\bpermission to\b",
            r"\bconsent to\b",
            r"\bpermission for\b",
            r"\bwould you like us to\b",
            r"\bcan vedozy\b",
            r"\bmay vedozy\b"
        ]

        asks_permission = any(
            re.search(pattern, text)
            for pattern in permission_patterns
        )

        if not asks_permission:
            return False, False

        phone_requested = bool(re.search(
            r"\b(phone|call|calling|telephone)\b",
            text
        ))

        whatsapp_requested = bool(re.search(
            r"\b(whatsapp|whats app)\b",
            text
        ))

        return phone_requested, whatsapp_requested

    @staticmethod
    def detect_withdrawal(text):
        text = ConsentManager.normalise(text)

        generic_withdrawal = bool(re.search(
            r"\b(withdraw my consent|revoke my consent|"
            r"stop contacting me|do not contact me|"
            r"don't contact me|opt out|opt-out)\b",
            text
        ))

        if generic_withdrawal:
            return {
                "phone_consent": WITHDRAWN,
                "whatsapp_consent": WITHDRAWN
            }

        phone_withdrawal = False
        whatsapp_withdrawal = False

        sentences = re.split(r"[.!?\n]+", text)

        for sentence in sentences:
            sentence = sentence.strip()

            if not sentence:
                continue

            phone_patterns = [
                r"\b(stop|withdraw|revoke|opt out of|opt-out of)\b"
                r".{0,50}\b(phone calls?|calls?|calling|telephone)\b",

                r"\b(don't|do not|no longer)\b"
                r".{0,50}\b(call|calling|phone|telephone)\b",

                r"\b(stop calling me|stop calling|"
                r"don't call me|do not call me)\b",

                r"\b(no longer|don't|do not)\b"
                r".{0,50}\b(give|grant|provide)\b"
                r".{0,40}\b(permission|consent)\b"
                r".{0,40}\b(phone calls?|calls?|calling|telephone)\b",

                r"\b(withdraw|revoke)\s+(my\s+)?phone consent\b"
            ]

            if any(re.search(pattern, sentence) for pattern in phone_patterns):
                phone_withdrawal = True

            whatsapp_patterns = [
                r"\b(stop|withdraw|revoke|opt out of|opt-out of)\b"
                r".{0,50}\b(whatsapp|whats app|messages|messaging)\b",

                r"\b(don't|do not)\b.{0,50}\b"
                r"(send|sending|message|messaging)\b.{0,30}\b"
                r"(whatsapp|whats app)\b",

                r"\b(withdraw|revoke)\s+(my\s+)?whatsapp consent\b"
            ]

            if any(re.search(pattern, sentence) for pattern in whatsapp_patterns):
                whatsapp_withdrawal = True

        decisions = {}

        if phone_withdrawal:
            decisions["phone_consent"] = WITHDRAWN

        if whatsapp_withdrawal:
            decisions["whatsapp_consent"] = WITHDRAWN

        return decisions

    @staticmethod
    def detect_decisions(
        customer_message,
        phone_requested,
        whatsapp_requested
    ):
        text = ConsentManager.normalise(customer_message)

        decisions = ConsentManager.detect_withdrawal(text)

        clauses = re.split(
            r"[,;]|\bbut\b|\bhowever\b|\bwhereas\b|[.!?\n]+",
            text
        )

        negative_pattern = (
            r"\b(no|not|don't|doesn't|didn't|"
            r"decline|refuse|without|never|"
            r"cannot|can't|won't|not interested)\b"
        )

        continued_agreement_pattern = (
    r"\bi\s+(?:(?:still|now)\s+|continue to\s+)?agree\b"
    r"|"
    r"\bi agree to receive\b"
)

        for clause in clauses:
            clause = clause.strip()

            if not clause:
                continue

            negative = bool(re.search(negative_pattern, clause))

            positive = bool(re.search(
                r"\b(yes|agree|consent|authorize|authorise|"
                r"allow|sure|okay|alright|fine|go ahead)\b",
                clause
            ))

            mentions_phone = bool(re.search(
                r"\b(phone|calls?|calling|telephone)\b",
                clause
            ))

            mentions_whatsapp = bool(re.search(
                r"\b(whatsapp|whats app)\b",
                clause
            ))

            if (
                mentions_phone
                and "phone_consent" not in decisions
            ):
                explicit_phone_grant = bool(re.search(
                    r"\b(you may|you can|please call|"
                    r"call me|contact me by phone|"
                    r"contact me by telephone|"
                    r"i consent|i authorize|i authorise|"
                    r"i allow|happy to receive)\b|"
                    r"\bi am open (?:for|to)\s+"
                    r"(?:receiving\s+)?(?:phone\s+)?calls?\b|"
                    r"\bi'm open (?:for|to)\s+"
                    r"(?:receiving\s+)?(?:phone\s+)?calls?\b|"
                    + continued_agreement_pattern,
                    clause
                ))

                if explicit_phone_grant and not negative:
                    decisions["phone_consent"] = GRANTED

                elif negative and not explicit_phone_grant:
                    decisions["phone_consent"] = DECLINED

                elif phone_requested and positive and not negative:
                    decisions["phone_consent"] = GRANTED

            if (
                mentions_whatsapp
                and "whatsapp_consent" not in decisions
            ):
                explicit_whatsapp_grant = bool(re.search(
                    r"\b(you may|you can|please message|"
                    r"message me|contact me on whatsapp|"
                    r"contact me via whatsapp|"
                    r"i consent|i authorize|i authorise|"
                    r"i allow|happy to receive)\b|"
                    + continued_agreement_pattern,
                    clause
                ))

                if explicit_whatsapp_grant and not negative:
                    decisions["whatsapp_consent"] = GRANTED

                elif negative and not explicit_whatsapp_grant:
                    decisions["whatsapp_consent"] = DECLINED

                elif whatsapp_requested and positive and not negative:
                    decisions["whatsapp_consent"] = GRANTED

        simple_yes = bool(re.fullmatch(
            r"(yes|yes please|sure|okay|ok|alright|"
            r"go ahead|i agree|i consent)[.!]?",
            text
        ))

        simple_no = bool(re.fullmatch(
            r"(no|no[, ]+thanks|no[, ]+thank you|i decline)[.!]?",
            text
        ))

        if simple_yes:
            if phone_requested and "phone_consent" not in decisions:
                decisions["phone_consent"] = GRANTED

            if whatsapp_requested and "whatsapp_consent" not in decisions:
                decisions["whatsapp_consent"] = GRANTED

        elif simple_no:
            if phone_requested and "phone_consent" not in decisions:
                decisions["phone_consent"] = DECLINED

            if whatsapp_requested and "whatsapp_consent" not in decisions:
                decisions["whatsapp_consent"] = DECLINED

        return decisions

    def process_consent(self, conversation_id, history):
        if not history:
            return None

        customer_message, assistant_message = (
            self.get_latest_customer_context(history)
        )

        if not customer_message:
            return None

        phone_requested, whatsapp_requested = (
            self.detect_requested_channels(assistant_message)
        )

        updates = self.detect_decisions(
            customer_message,
            phone_requested,
            whatsapp_requested
        )

        if not updates:
            logger.info(
                "No explicit consent decision detected for %s",
                conversation_id
            )
            return None

        qualification = self.store.get_qualification(conversation_id)

        if qualification is None:
            self.store.create_qualification(conversation_id)

        result = self.store.update_qualification(
            conversation_id,
            updates
        )

        logger.info(
            "Consent updated for %s: %s",
            conversation_id,
            updates
        )

        return result


qualification_manager = None
