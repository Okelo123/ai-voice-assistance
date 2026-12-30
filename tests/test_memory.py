import json
import unittest
from pathlib import Path

from ai.memory import ConversationMemory


KNOWLEDGE_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "knowledge.json"
)
with KNOWLEDGE_PATH.open(encoding="utf-8") as knowledge_file:
    SERVICES = json.load(knowledge_file)["services"]


class ConversationMemoryTests(unittest.TestCase):
    def test_collects_details_locally_and_redacts_model_history(self):
        memory = ConversationMemory()
        memory.add_assistant_message("May I have your name?")
        memory.add_user_message("Alex Morgan", SERVICES)
        memory.add_assistant_message("What phone number can reach you?")
        memory.add_user_message("+1 555-010-1234", SERVICES)
        memory.add_assistant_message("What is your email address?")
        memory.add_user_message("alex@example.test", SERVICES)
        memory.add_user_message(
            "I need help with AI automation and would like a callback.",
            SERVICES,
        )
        memory.add_assistant_message(
            "You told me your name is Alex Morgan."
        )

        self.assertEqual(memory.customer.name, "Alex Morgan")
        self.assertEqual(memory.customer.phone, "+1 555-010-1234")
        self.assertEqual(memory.customer.email, "alex@example.test")
        self.assertEqual(
            memory.customer.interest,
            "AI solutions and automation",
        )
        self.assertTrue(memory.customer.requested_callback)

        model_text = "\n".join(
            message["content"]
            for message in memory.model_messages("system prompt")
        )
        self.assertNotIn("Alex Morgan", model_text)
        self.assertNotIn("+1 555-010-1234", model_text)
        self.assertNotIn("alex@example.test", model_text)
        self.assertIn("name_collected", model_text)
        self.assertIn("AI solutions and automation", model_text)

    def test_answers_name_recall_from_current_session_memory(self):
        memory = ConversationMemory()
        memory.add_assistant_message("May I have your name?")
        memory.add_user_message("Jordan", SERVICES)

        self.assertEqual(
            memory.answer_memory_question("What did I say my name was?"),
            "You told me your name is Jordan.",
        )

        memory.add_assistant_message(
            "You told me your name is Jordan."
        )
        memory.add_user_message("Thanks.", SERVICES)
        self.assertEqual(memory.customer.name, "Jordan")

        alternate = ConversationMemory()
        alternate.add_assistant_message("What is your name?")
        alternate.add_user_message("I'm Casey.", SERVICES)
        self.assertEqual(alternate.customer.name, "Casey")
        self.assertNotIn("Casey", alternate.messages[-1]["content"])

    def test_callback_preference_can_be_declined_or_requested(self):
        memory = ConversationMemory()
        self.assertIsNone(memory.customer.requested_callback)

        memory.add_user_message("I do not want a callback.", SERVICES)
        self.assertFalse(memory.customer.requested_callback)

        memory.add_user_message("Please call me back.", SERVICES)
        self.assertTrue(memory.customer.requested_callback)

    def test_callback_intake_tracks_next_missing_detail_in_order(self):
        memory = ConversationMemory()
        self.assertIsNone(memory.customer.preferred_time)

        memory.add_user_message("I need Brian.", SERVICES)
        self.assertEqual(memory.next_missing_detail(), "name")

        memory.add_assistant_message("May I have your name?")
        memory.add_user_message("Jordan", SERVICES)
        self.assertEqual(memory.next_missing_detail(), "phone")

        memory.add_assistant_message("What phone number can reach you?")
        memory.add_user_message("555-010-1234", SERVICES)
        self.assertEqual(memory.next_missing_detail(), "interest")

        memory.add_assistant_message("What service would you need help with?")
        memory.add_user_message("I need website development.", SERVICES)
        self.assertEqual(memory.next_missing_detail(), "callback_preference")

        memory.add_assistant_message("Would you like a callback?")
        memory.add_user_message("Yes", SERVICES)
        self.assertEqual(memory.next_missing_detail(), "preferred_time")

        memory.add_assistant_message(
            "What time would be convenient for a callback?"
        )
        memory.add_user_message("Tomorrow at 3 PM", SERVICES)
        self.assertEqual(memory.customer.preferred_time, "Tomorrow at 3 PM")
        self.assertIsNone(memory.next_missing_detail())
        self.assertNotIn("Tomorrow at 3 PM", memory.messages[-1]["content"])


if __name__ == "__main__":
    unittest.main()
