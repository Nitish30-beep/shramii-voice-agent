import os
from datetime import date, timedelta
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
SLOTS = ["09-11", "11-13", "14-16", "16-18"]
TOMORROW = date.today() + timedelta(days=1)
MAX_ATTEMPTS = 3

def model_name():
    return os.getenv("MODEL", "offline")

MENU = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
REPLIES = {
    "confirm": "Thank you, your visit is noted. A few quick questions.",
    "cancel": "Your visit is cancelled. Thank you.",
    "reschedule": "Sure, let us find a new time.",
    "wrong_key": "Sorry, that is not a valid option.",
    "no_answer": "No answer. We will try again.",
}
QUESTIONS = ["What is the problem with the appliance? / Appliance mein kya dikkat hai?",
             "Any landmark near your address? / Pata ke paas koi landmark?",
             "Which time slot do you prefer? / Kaunsa time theek rahega?"]
SAFETY_MSG = ("Please stop using the appliance. If it is safe, switch off its power and do not touch it. "
              "If there is fire, leave and call 112. A person from our team will call you now.")
