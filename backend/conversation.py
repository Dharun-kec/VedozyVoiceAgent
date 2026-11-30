
from backend.database.database_factory import get_conversation_store


class ConversationManager:

    def __init__(self):
        self.store = get_conversation_store()

    def create_conversation(self, customer_phone=None):
        return self.store.create_conversation(customer_phone)

    def conversation_exists(self, conversation_id):
        return self.store.conversation_exists(conversation_id)

    def add_message(self, conversation_id, role, content):
        self.store.add_message(conversation_id, role, content)

    def get_history(self, conversation_id):
        return self.store.get_history(conversation_id)

    def get_conversation(self, conversation_id):
        return self.store.get_conversation(conversation_id)

    def get_conversations_by_phone(self, customer_phone):
        return self.store.get_conversations_by_phone(customer_phone)

    def delete_conversation(self, conversation_id):
        return self.store.delete_conversation(conversation_id)


conversation_manager = ConversationManager()
