
import re

NUTRIENTS = {
    "energy": ["energy", "calories"],
    "carbohydrates": ["total carbohydrates", "total carbohydrate", "carbohydrates", "carbohydrate"],
    "sugar": ["total sugars", "added sugars", "sugars", "sugar"],
    "protein": ["protein"],
    "total_fat": ["total fat"],
    "saturated_fat": ["saturated fat"],
    "trans_fat": ["trans fat"],
    "sodium": ["sodium"],
    "salt": ["salt"],
    "potassium": ["potassium"],
    "phosphorus": ["phosphorus"],
    "calcium": ["calcium"],
    "vitamin_d": ["vitamin d", "vitamin d3"],
    "fiber": ["dietary fiber", "dietary fibre", "fiber", "fibre"]
}

HEALTH_FOCUS = {
    "Diabetes": {
        "nutrients": ["carbohydrates", "sugar", "fiber"],
        "description": "Carbohydrates and sugars contribute to carbohydrate intake. Fiber is also useful nutrition information."
    },
    "Hypertension": {
        "nutrients": ["sodium", "salt"],
        "description": "Sodium and salt information can help users review their overall sodium intake."
    },
    "Kidney Disease": {
        "nutrients": ["sodium", "potassium", "phosphorus"],
        "description": "Sodium, potassium and phosphorus may be relevant to an individual's kidney-related dietary guidance."
    },
    "Bone Health": {
        "nutrients": ["calcium", "vitamin_d", "protein"],
        "description": "Calcium, vitamin D and protein are nutrients associated with bone health."
    }
}


def extract_nutrition(text):

    results = {}
    lines = str(text).lower().splitlines()

    for nutrient, keywords in NUTRIENTS.items():

        for line in lines:

            matched_keyword = None

            for keyword in keywords:
                if re.search(r"\b" + re.escape(keyword) + r"\b", line):
                    matched_keyword = keyword
                    break

            if not matched_keyword:
                continue

            pattern = (
                r"\b" + re.escape(matched_keyword) +
                r"\b\s*[:\-]?\s*"
                r"(\d+(?:\.\d+)?)\s*"
                r"(kcal|kj|mg|mcg|µg|ug|g)\b"
            )

            match = re.search(pattern, line)

            if match:
                results[nutrient] = {
                    "value": float(match.group(1)),
                    "unit": match.group(2),
                    "original_text": line.strip()
                }
                break

    return results


def analyze_health_conditions(nutrition, condition):

    if condition not in HEALTH_FOCUS:
        return {
            "condition": condition,
            "nutrients": {},
            "description": "Condition not supported."
        }

    selected = HEALTH_FOCUS[condition]["nutrients"]

    analysis = {}

    for nutrient in selected:

        analysis[nutrient] = nutrition.get(
            nutrient,
            {
                "value": None,
                "unit": "",
                "original_text": "Not found on recognized label"
            }
        )

    return {
        "condition": condition,
        "nutrients": analysis,
        "description": HEALTH_FOCUS[condition]["description"]
    }


def calculate_serving_values(nutrition, serving_multiplier):

    scaled = {}

    for nutrient, details in nutrition.items():

        scaled[nutrient] = {
            **details,
            "value": round(
                details["value"] * serving_multiplier,
                2
            )
        }

    return scaled
