from ai.brain import KNOWLEDGE_BASE, ask_ai
from ai.memory import ConversationMemory
from voice.speech_to_text import listen
from voice.text_to_speech import speak
import time


EXIT_WORDS = {"exit", "quit", "goodbye", "stop", "bye"}



def start_assistant():

    memory = ConversationMemory()

    greeting = (
        "Hello, I am JumaAI Receptionist. "
        "How can I help you today?"
    )


    print("\nAssistant:", greeting)

    speak(greeting)
    memory.add_assistant_message(greeting)


    while True:

        try:


            user_input = listen()


            if not user_input:
                continue



            print(
                "\nCustomer:",
                user_input
            )



            if user_input.lower().strip() in EXIT_WORDS:


                goodbye = (
                    "Thank you for contacting JumaAI. "
                    "Have a great day."
                )


                print(
                    "\nAssistant:",
                    goodbye
                )


                speak(goodbye)

                break


            memory.add_user_message(
                user_input,
                KNOWLEDGE_BASE.get("services", [])
            )

            answer = memory.answer_memory_question(user_input)
            if answer is None:
                print("[AI] Generating response...")
                answer = ask_ai(memory)

            if not answer:
                answer = (
                    "I'm sorry, I couldn't generate a response. "
                    "Would you like to leave a callback request?"
                )

            memory.add_assistant_message(answer)


            print(
                "\nAssistant:",
                answer
            )


            speak(
                answer
            )


            # allow SAPI to completely release microphone
            time.sleep(0.5)



        except KeyboardInterrupt:


            print(
                "\nStopping assistant..."
            )


            speak(
                "Thank you for contacting JumaAI. Goodbye."
            )

            break



        except Exception as error:


            print(
                "[SYSTEM ERROR]",
                error
            )


            speak(
                "Sorry, I am having trouble processing your request."
            )




if __name__ == "__main__":

    start_assistant()