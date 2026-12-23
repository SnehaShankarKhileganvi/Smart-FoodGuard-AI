
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ALLERGEN_FILE = BASE_DIR / "data" / "allergens.json"

with open(ALLERGEN_FILE, "r", encoding="utf-8") as file:
    ALLERGEN_DATA = json.load(file)


def normalize_text(text):
    text = str(text).lower()
    text = text.replace("-", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def prepare_text(text):
    if isinstance(text, list):
        text = " ".join(str(item) for item in text)

    return normalize_text(text)


def find_matches(text, keyword):
    text = prepare_text(text)
    keyword = normalize_text(keyword)

    if not keyword:
        return False

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(keyword)
        + r"(?![a-z0-9])"
    )

    return bool(re.search(pattern, text))


def detect_allergens(text):
    normalized_text = prepare_text(text)
    detected = []

    for allergen, keywords in ALLERGEN_DATA.items():
        for keyword in keywords:
            if find_matches(normalized_text, keyword):
                detected.append(allergen)
                break

    return sorted(set(detected))


def get_allergen_evidence(text):
    normalized_text = prepare_text(text)
    evidence = {}

    for allergen, keywords in ALLERGEN_DATA.items():
        matched_keywords = []

        for keyword in keywords:
            if find_matches(normalized_text, keyword):
                matched_keywords.append(keyword)

        if matched_keywords:
            evidence[allergen] = sorted(set(matched_keywords))

    return evidence


def extract_contains_statements(text):
    """
    Extract allergen declarations from label text.
    Excludes unrelated storage and product information.
    """

    original_text = str(text).lower()

    patterns = [
        r"contains\s*[:\-]?\s*([^.;\n]+)",
        r"allergen information\s*[:\-]?\s*([^.;\n]+)"
    ]

    stop_phrases = [
        "store in",
        "storage",
        "net wt",
        "net weight",
        "best before",
        "manufactured",
        "marketed by",
        "mfd",
        "expiry",
        "use before",
        "keep in"
    ]

    statements = []

    for pattern in patterns:
        matches = re.findall(pattern, original_text)

        for match in matches:
            statement = match.strip()

            for stop in stop_phrases:
                position = statement.find(stop)

                if position != -1:
                    statement = statement[:position].strip()

            statement = statement.strip(" :,-")

            if statement:
                statements.append(statement)

    return list(dict.fromkeys(statements))
