
import re

NUTRIENTS = {
    "Energy": ["energy", "calories"],
    "Total Fat": ["total fat", "fat"],
    "Saturated Fat": ["saturated fat"],
    "Trans Fat": ["trans fat"],
    "Carbohydrates": ["total carbohydrate", "carbohydrate", "carbs"],
    "Sugar": ["total sugars", "total sugar", "sugar"],
    "Added Sugar": ["added sugars", "added sugar"],
    "Protein": ["protein"],
    "Dietary Fibre": ["dietary fibre", "dietary fiber", "fibre", "fiber"],
    "Sodium": ["sodium"],
    "Potassium": ["potassium"],
    "Calcium": ["calcium"],
    "Iron": ["iron"],
    "Phosphorus": ["phosphorus"]
}

UNITS = r"(?:mg|mcg|µg|g|kcal|kj)"

def extract_nutrition(text):
    text = str(text).lower()
    text = text.replace(",", " ")

    results = {}

    for nutrient, keywords in NUTRIENTS.items():
        for keyword in keywords:
            pattern = (
                r"(?<![a-z])" + re.escape(keyword) +
                r"(?![a-z])\s*[:\-]?\s*"
                r"(\d+(?:\.\d+)?)\s*(" + UNITS + r")?"
            )

            match = re.search(pattern, text)

            if match:
                value = float(match.group(1))
                unit = match.group(2) or "unit not detected"

                results[nutrient] = {
                    "value": value,
                    "unit": unit
                }
                break

    return results


def analyze_health_conditions(nutrition, selected_conditions):
    warnings = {}

    rules = {
        "Diabetes": ["Sugar", "Added Sugar", "Carbohydrates"],
        "Hypertension": ["Sodium"],
        "Kidney Disease": ["Potassium", "Sodium", "Phosphorus"],
        "Bone Health": ["Calcium"]
    }

    for condition in selected_conditions:
        relevant = rules.get(condition, [])
        available = {
            nutrient: nutrition[nutrient]
            for nutrient in relevant
            if nutrient in nutrition
        }

        if available:
            warnings[condition] = available
        else:
            warnings[condition] = {
                "message": "Relevant nutrient information was not found on the label."
            }

    return warnings
