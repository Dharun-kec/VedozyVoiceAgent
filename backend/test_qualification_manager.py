
import uuid

from backend.qualification_manager import qualification_manager


conversation_id = f"manager-test-{uuid.uuid4()}"

test_history = [
   {
    "role": "user",
    "content": "My name is Arun. I run ABC Manufacturing, a manufacturing company."
},
    {
        "role": "assistant",
        "content": "What do you manufacture?"
    },
    {
        "role": "user",
        "content": "We manufacture precision metal components and supply OEM manufacturers."
    },
    {
        "role": "assistant",
        "content": "How do you currently acquire customers?"
    },
    {
        "role": "user",
        "content": "Through referrals and IndiaMART. Follow-ups are poor."
    },
    {
        "role": "assistant",
        "content": "What would you like to achieve?"
    },
    {
        "role": "user",
        "content": "We want 20-30 relevant OEM buyers every month."
    }
]


print("\n1. Syncing qualification...")

record = qualification_manager.sync_qualification(
    conversation_id,
    test_history
)

print("\n2. Retrieved qualification record:")

for field, value in record.items():
    print(f"{field}: {value}")


print("\n3. Verifying saved information...")

assert record["name"] == "Arun"
assert record["company"] == "ABC Manufacturing"
assert record["industry"] == "manufacturing"
assert "precision metal components" in record["products"].lower()
assert record["desired_outcomes"] != ""

print("\nSUCCESS: Qualification manager test passed!")
print("Test conversation ID:", conversation_id)
