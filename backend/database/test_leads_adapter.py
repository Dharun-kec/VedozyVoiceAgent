
from backend.database.leads_sheets_adapter import GoogleSheetsLeadStore


def test_lead_adapter():
    store = GoogleSheetsLeadStore()

    print("Google Sheets connection successful!")

    # Create a test lead
    lead = store.create_lead(
        name="Test Customer",
        phone="9999999999",
        company="Test Manufacturing",
        industry="Manufacturing",
        lead_source="Manual Test",
        status="New",
        notes="Test lead - safe to delete"
    )

    lead_id = lead["lead_id"]

    print("\nLead created:")
    print(lead)

    # Retrieve the lead
    retrieved_lead = store.get_lead(lead_id)

    assert retrieved_lead is not None
    assert retrieved_lead["name"] == "Test Customer"

    print("\nLead retrieval successful!")

    # Update the lead
    updated = store.update_lead(
        lead_id,
        {
            "status": "Qualified",
            "notes": "Lead adapter test completed"
        }
    )

    assert updated is True

    # Verify the update
    updated_lead = store.get_lead(lead_id)

    assert updated_lead["status"] == "Qualified"

    print("\nLead update successful!")

    # List leads
    leads = store.list_leads()

    assert any(item["lead_id"] == lead_id for item in leads)

    print("\nLead listing successful!")
    print("Total leads:", len(leads))

    print("\nALL TESTS PASSED!")


if __name__ == "__main__":
    test_lead_adapter()
