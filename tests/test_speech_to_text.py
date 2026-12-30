import unittest
from unittest.mock import MagicMock, patch, sentinel

from voice import speech_to_text


class SpeechToTextTests(unittest.TestCase):
    def test_listen_uses_silence_to_end_unlimited_phrases(self):
        microphone = MagicMock()
        microphone.__enter__.return_value = sentinel.source
        audio = sentinel.audio

        def recognize_after_microphone_closes(captured_audio):
            self.assertIs(captured_audio, audio)
            microphone.__exit__.assert_called_once()
            return "  hello there  "

        with (
            patch.object(
                speech_to_text.sr,
                "Microphone",
                return_value=microphone,
            ),
            patch.object(
                speech_to_text.recognizer,
                "adjust_for_ambient_noise",
            ),
            patch.object(
                speech_to_text.recognizer,
                "listen",
                return_value=audio,
            ) as listen,
            patch.object(
                speech_to_text.recognizer,
                "recognize_google",
                side_effect=recognize_after_microphone_closes,
            ),
        ):
            self.assertEqual(speech_to_text.listen(), "hello there")

        self.assertEqual(speech_to_text.recognizer.pause_threshold, 1.5)
        self.assertEqual(
            listen.call_args.kwargs,
            {"timeout": 5, "phrase_time_limit": None},
        )


if __name__ == "__main__":
    unittest.main()
