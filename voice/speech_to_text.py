import speech_recognition as sr


recognizer = sr.Recognizer()


def listen():

    with sr.Microphone() as source:

        print("🎤 Listening...")

        # Reduce background noise
        recognizer.adjust_for_ambient_noise(
            source,
            duration=0.5
        )

        try:

            audio = recognizer.listen(
                source,
                timeout=5,
                phrase_time_limit=10
            )


            text = recognizer.recognize_google(
                audio
            )

            print(
                "Customer:",
                text
            )

            return text.lower()


        except sr.WaitTimeoutError:

            print("No speech detected")
            return ""


        except sr.UnknownValueError:

            print("Could not understand")
            return ""


        except sr.RequestError:

            print("Speech service unavailable")
            return ""


        except Exception as e:

            print(
                "Speech error:",
                e
            )

            return ""