import json
import os
from datetime import datetime

HISTORY_FILE = "data/scan_history.json"


def save_history(product_name, detected_allergens, risks):

    history = []

    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as file:
            history = json.load(file)

    record = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "product": product_name,
        "detected_allergens": detected_allergens,
        "personal_risks": risks
    }

    history.append(record)

    with open(HISTORY_FILE, "w") as file:
        json.dump(history, file, indent=4)


def load_history():

    if not os.path.exists(HISTORY_FILE):
        return []

    with open(HISTORY_FILE, "r") as file:
        return json.load(file)
