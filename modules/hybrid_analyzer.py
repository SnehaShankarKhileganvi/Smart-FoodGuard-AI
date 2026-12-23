
import json
import re
from pathlib import Path

from rapidfuzz import fuzz

from modules.text_cleaner import (
    extract_ingredients,
    extract_contains_statements,
    extract_precautionary_statements
)

BASE_DIR = Path(__file__).resolve().parent.parent
ALLERGEN_FILE = BASE_DIR / "data" / "allergens.json"

with open(ALLERGEN_FILE, "r", encoding="utf-8") as file:
    ALLERGEN_DATA = json.load(file)


# Additional ingredient synonyms
SYNONYMS = {
    "milk": [
        "milk solids", "milk powder", "skimmed milk",
        "whey protein", "caseinate", "sodium caseinate",
        "lactalbumin", "lactose", "milk fat"
    ],
    "peanuts": [
        "ground nut", "groundnut paste",
        "peanut butter", "arachis oil"
    ],
    "tree_nuts": [
        "almond flour", "almond milk", "cashew paste",
        "hazelnut paste", "pistachio paste"
    ],
    "soy": [
        "soya flour", "soy protein", "soya protein",
        "soybean oil", "soya lecithin"
    ],
    "wheat": [
        "wheat starch", "wheat bran",
        "wheat germ", "durum wheat"
    ],
    "eggs": [
        "egg powder", "dried egg",
        "egg albumen", "ovalbumin"
    ],
    "fish": [
        "fish extract", "fish sauce",
        "anchovy", "anchovies"
    ],
    "shellfish": [
        "crustacean", "crustaceans",
        "shellfish extract"
    ],
    "sesame": [
        "sesame oil", "sesame paste",
        "sesame flour"
    ]
}


def normalize(value):
    value = str(value).lower()
    value = value.replace("-", " ")
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def get_terms(allergen):
    original = ALLERGEN_DATA.get(allergen, [])
    extra = SYNONYMS.get(allergen, [])

    return list(set(
        normalize(term)
        for term in original + extra
        if term
    ))


def exact_match(text, term):
    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(term)
        + r"(?![a-z0-9])"
    )
    return bool(re.search(pattern, text))


def fuzzy_match(ingredient, terms):
    ingredient = normalize(ingredient)

    if not ingredient:
        return None

    for term in terms:

        if exact_match(ingredient, term):
            return {
                "term": term,
                "method": "Exact / synonym match"
            }

        score = fuzz.ratio(ingredient, term)

        if score >= 90 and len(term) >= 5:
            return {
                "term": term,
                "method": "Fuzzy OCR correction",
                "similarity": round(score, 1)
            }

    return None


def analyze_label(text, selected_profile=None):

    raw_text = str(text)
    normalized_text = normalize(raw_text)

    ingredients = extract_ingredients(raw_text)

    direct = extract_contains_statements(raw_text)

    precautionary = extract_precautionary_statements(
        raw_text
    )

    direct_text = normalize(" ".join(direct))
    precautionary_text = normalize(
        " ".join(precautionary)
    )

    detected = []
    evidence = {}
    screening = {}

    selected_profile = selected_profile or []

    for allergen in ALLERGEN_DATA:

        terms = get_terms(allergen)

        matched_terms = []
        methods = []

        for term in terms:

            if exact_match(normalized_text, term):
                matched_terms.append(term)
                methods.append("Exact match")

        for ingredient in ingredients:

            result = fuzzy_match(ingredient, terms)

            if result:
                matched_terms.append(result["term"])
                methods.append(result["method"])

        matched_terms = sorted(set(matched_terms))

        if not matched_terms:
            continue

        detected.append(allergen)

        direct_match = any(
            exact_match(direct_text, term)
            for term in terms
        )

        precautionary_match = any(
            exact_match(precautionary_text, term)
            for term in terms
        )

        evidence[allergen] = {
            "matched_terms": matched_terms,
            "methods": sorted(set(methods)),
            "direct_contains": direct_match,
            "precautionary_warning": precautionary_match
        }

        if allergen in selected_profile:

            if direct_match:
                level = "High Priority Warning"
                reason = "Listed in a direct Contains declaration."

            elif precautionary_match:
                level = "Precautionary Warning"
                reason = "Listed in a precautionary statement."

            else:
                level = "Ingredient Match"
                reason = "A matching ingredient or synonym was detected."

            screening[allergen] = {
                "level": level,
                "reason": reason
            }

    return {
        "ingredients": ingredients,
        "allergens": sorted(set(detected)),
        "evidence": evidence,
        "direct": direct,
        "precautionary": precautionary,
        "personal_risks": [
            allergen for allergen in detected
            if allergen in selected_profile
        ],
        "screening": screening
    }
