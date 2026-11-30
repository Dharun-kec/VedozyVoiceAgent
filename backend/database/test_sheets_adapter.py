
from backend.database.sheets_adapter import GoogleSheetsConversationStore

db = GoogleSheetsConversationStore()

# Create a conversation
conversation_id = db.create_conversation()

# Add messages
db.add_message(
    conversation_id,
    "user",
    "My company is Vedozy."
)

db.add_message(
    conversation_id,
    "assistant",
    "Welcome to Vedozy!"
)

# Retrieve conversation
conversation = db.get_conversation(conversation_id)

print("Conversation ID:", conversation_id)
print("Conversation data:", conversation)

# Verify persistence
assert db.conversation_exists(conversation_id)
assert len(db.get_history(conversation_id)) == 2

print("SUCCESS: Google Sheets database adapter is working!")
