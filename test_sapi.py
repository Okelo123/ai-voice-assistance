import win32com.client


speaker = win32com.client.Dispatch("SAPI.SpVoice")
print("[SAPI] Speaking...")
speaker.Speak("Hello Juma. This is Windows speech synthesis test.")
print("[SAPI] Finished")
