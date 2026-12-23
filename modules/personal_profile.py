def create_profile(selected_allergens):
    return {
        "allergens": selected_allergens
    }


def check_personal_risk(detected_allergens, profile):

    user_allergens = profile.get("allergens", [])

    risks = [
        allergen
        for allergen in detected_allergens
        if allergen in user_allergens
    ]

    return risks
