
import uuid

from backend.database.qualifications_sheets_adapter import (
    GoogleSheetsQualificationStore
)

store = GoogleSheetsQualificationStore()

# Create a unique test conversation ID
conversation_id = f"test-{uuid.uuid4()}"

print("\n1. Creating qualification...")
created = store.create_qualification(conversation_id)
print(created)

print("\n2. Updating qualification...")
updated = store.update_qualification(
    conversation_id,
    {
        "name": "Test Customer",
        "company": "ABC Manufacturing",
        "industry": "Manufacturing",
        "business_challenges": "Difficulty acquiring customers"
    }
)
print(updated)

print("\n3. Retrieving qualification...")
retrieved = store.get_qualification(conversation_id)
print(retrieved)

print("\n4. Checking results...")

assert retrieved["name"] == "Test Customer"
assert retrieved["company"] == "ABC Manufacturing"
assert retrieved["industry"] == "Manufacturing"

print("\nSUCCESS: Qualification storage test passed!")
