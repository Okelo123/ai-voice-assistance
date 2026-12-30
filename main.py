from ai.brain import ask_ai
from voice.speech_to_text import listen
from voice.text_to_speech import speak



def start_assistant():

    speak(
        "Hello, I am JumaAI Customer Assistant. "
        "How can I help you today?"
    )


    while True:

        try:

            user_input = listen()


            if not user_input:
                continue


            if user_input.lower() in [
                "exit",
                "quit",
                "goodbye",
                "stop"
            ]:

                speak(
                    "Thank you for contacting JumaAI. "
                    "Have a great day."
                )

                break


            answer = ask_ai(
                user_input
            )


            speak(
                answer
            )


        except KeyboardInterrupt:

            speak(
                "Goodbye. Thank you for using JumaAI."
            )

            break


        except Exception as error:

            print(
                "System Error:",
                error
            )

            speak(
                "Sorry, I am having trouble processing your request. "
                "Please try again."
            )



if __name__ == "__main__":

    start_assistant()