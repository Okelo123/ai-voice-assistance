import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ai.memory import ConversationMemory


with patch.dict(os.environ, {"OPENROUTER_API_KEY": "unit-test-key"}):
    from ai import brain


class BrainTests(unittest.TestCase):
    def test_request_includes_previous_conversation_turns(self):
        memory = ConversationMemory()
        services = brain.KNOWLEDGE_BASE["services"]
        memory.add_user_message("I need a website.", services)
        memory.add_assistant_message("What kind of website do you need?")
        memory.add_user_message("For my farming business.", services)
        fake_response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="I can help with that.")
                )
            ]
        )

        with patch.object(
            brain.client.chat.completions,
            "create",
            return_value=fake_response,
        ) as create:
            brain.ask_ai(memory)

        request_messages = create.call_args.kwargs["messages"]
        conversation = request_messages[1:]
        self.assertEqual(
            conversation,
            [
                {"role": "user", "content": "I need a website."},
                {
                    "role": "assistant",
                    "content": "What kind of website do you need?",
                },
                {"role": "user", "content": "For my farming business."},
            ],
        )

    def test_request_includes_verified_knowledge_without_contact_pii(self):
        memory = ConversationMemory()
        services = brain.KNOWLEDGE_BASE["services"]
        memory.add_user_message(
            "My name is Jordan Example, my phone is 555-010-1234, "
            "and my email is jordan@example.test. I need a website.",
            services,
        )
        fake_response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="I can help with that.")
                )
            ]
        )

        with patch.object(
            brain.client.chat.completions,
            "create",
            return_value=fake_response,
        ) as create:
            self.assertEqual(brain.ask_ai(memory), "I can help with that.")

        request_messages = create.call_args.kwargs["messages"]
        request_text = "\n".join(
            message["content"] for message in request_messages
        )
        self.assertIn("Brian Juma", request_text)
        self.assertIn("Website development", request_text)
        self.assertIn('"pricing": null', request_text)
        self.assertNotIn("Jordan Example", request_text)
        self.assertNotIn("555-010-1234", request_text)
        self.assertNotIn("jordan@example.test", request_text)


if __name__ == "__main__":
    unittest.main()
