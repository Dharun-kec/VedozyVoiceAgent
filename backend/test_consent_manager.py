
import unittest
from backend.consent_manager import ConsentManager


class TestConsentManager(unittest.TestCase):

    # --------------------------------------
    # PERMISSION REQUEST DETECTION
    # --------------------------------------

    def test_ordinary_question_is_not_consent_request(self):
        result = ConsentManager.detect_requested_channels(
            "Do you use WhatsApp to communicate with customers?"
        )
        self.assertEqual(result, (False, False))

    def test_phone_permission_request(self):
        result = ConsentManager.detect_requested_channels(
            "May we contact you by phone?"
        )
        self.assertEqual(result, (True, False))

    def test_whatsapp_permission_request(self):
        result = ConsentManager.detect_requested_channels(
            "May we contact you through WhatsApp?"
        )
        self.assertEqual(result, (False, True))

    def test_both_channel_permission_request(self):
        result = ConsentManager.detect_requested_channels(
            "May we contact you by phone and WhatsApp?"
        )
        self.assertEqual(result, (True, True))

    # --------------------------------------
    # BASIC CONSENT DECISIONS
    # --------------------------------------

    def test_yes_grants_requested_permissions(self):
        result = ConsentManager.detect_decisions(
            "Yes", True, True
        )
        self.assertEqual(result, {
            "phone_consent": "Granted",
            "whatsapp_consent": "Granted"
        })

    def test_no_declines_requested_permissions(self):
        result = ConsentManager.detect_decisions(
            "No, thank you", True, True
        )
        self.assertEqual(result, {
            "phone_consent": "Declined",
            "whatsapp_consent": "Declined"
        })

    def test_phone_only_permission(self):
        result = ConsentManager.detect_decisions(
            "I agree to phone calls", True, False
        )
        self.assertEqual(result, {
            "phone_consent": "Granted"
        })

    def test_whatsapp_only_refusal(self):
        result = ConsentManager.detect_decisions(
            "I do not want WhatsApp messages", False, True
        )
        self.assertEqual(result, {
            "whatsapp_consent": "Declined"
        })

    def test_unrelated_yes_is_not_consent(self):
        result = ConsentManager.detect_decisions(
            "Yes", False, False
        )
        self.assertEqual(result, {})

    # --------------------------------------
    # MIXED CONSENT
    # --------------------------------------

    def test_phone_granted_whatsapp_declined(self):
        result = ConsentManager.detect_decisions(
            "Yes to phone calls, no to WhatsApp",
            True,
            True
        )
        self.assertEqual(result, {
            "phone_consent": "Granted",
            "whatsapp_consent": "Declined"
        })

    def test_whatsapp_granted_phone_declined(self):
        result = ConsentManager.detect_decisions(
            "No phone calls, but WhatsApp is okay",
            True,
            True
        )
        self.assertEqual(result, {
            "phone_consent": "Declined",
            "whatsapp_consent": "Granted"
        })

    # --------------------------------------
    # INDEPENDENT CONSENT
    # --------------------------------------

    def test_whatsapp_permission_without_phone_permission(self):
        result = ConsentManager.detect_decisions(
            "Yes, WhatsApp is fine",
            False,
            True
        )
        self.assertEqual(result, {
            "whatsapp_consent": "Granted"
        })

    # --------------------------------------
    # UNCLEAR RESPONSES
    # --------------------------------------

    def test_maybe_does_not_grant_consent(self):
        result = ConsentManager.detect_decisions(
            "Maybe",
            True,
            True
        )
        self.assertEqual(result, {})

    # --------------------------------------
    # WITHDRAWAL
    # --------------------------------------

    def test_phone_withdrawal(self):
        result = ConsentManager.detect_decisions(
            "Please stop calling me",
            True,
            False
        )
        self.assertEqual(result, {
            "phone_consent": "Withdrawn"
        })

    def test_withdrawal_without_new_permission_request(self):
        result = ConsentManager.detect_decisions(
            "Please stop calling me",
            False,
            False
        )
        self.assertEqual(result, {
            "phone_consent": "Withdrawn"
        })


if __name__ == "__main__":
    unittest.main()
