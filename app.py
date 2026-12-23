import streamlit as st
import pandas as pd
import uuid
from datetime import datetime
from PIL import Image

from modules.statement_classifier import (
    train_classifier,
    load_classifier,
    predict_statement
)

from modules.ocr_engine import extract_text

from modules.text_cleaner import (
    clean_text,
    extract_ingredients,
    extract_contains_statements,
    extract_precautionary_statements
)

from modules.allergen_detector import (
    detect_allergens,
    get_allergen_evidence
)

from modules.personal_profile import (
    create_profile,
    check_personal_risk
)

from modules.product_comparison import compare_products

from modules.nutrition_analyzer import (
    extract_nutrition,
    analyze_health_conditions,
    calculate_serving_values
)

from utils.history import save_history, load_history


st.set_page_config(
    page_title="Smart FoodGuard AI",
    page_icon="🥗",
    layout="wide"
)


# CUSTOM DESIGN

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #f0fdf4, #f8fafc, #ecfdf5);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #064e3b, #047857);
}

[data-testid="stSidebar"] * {
    color: white !important;
}

h1 {
    color: #065f46 !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #047857 !important;
    font-weight: 700 !important;
}

[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 16px;
    border: 1px solid #d1fae5;
    box-shadow: 0 4px 14px rgba(6,78,59,.07);
}

.stButton > button {
    background: linear-gradient(90deg, #059669, #047857);
    color: white;
    border: 0;
    border-radius: 10px;
    padding: 10px 20px;
    font-weight: 700;
}

.stButton > button:hover {
    background: #065f46;
    color: white;
}

[data-testid="stFileUploader"] {
    background: white;
    border: 2px dashed #6ee7b7;
    border-radius: 14px;
    padding: 12px;
}

.stAlert {
    border-radius: 12px;
}

hr {
    border-color: #a7f3d0;
}
</style>
""", unsafe_allow_html=True)


# SESSION STATE

defaults = {
    "profile": [],
    "products": {},
    "last_result": None,
    "ocr_text": "",
    "product_name": "",
    "scan_count": 0,
    "corrected_ocr_text": "",
    "nutrition_results": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ALLERGEN NAMES

ALLERGEN_NAMES = {
    "milk": "Milk",
    "peanuts": "Peanuts",
    "tree_nuts": "Tree Nuts",
    "soy": "Soy",
    "wheat": "Wheat",
    "eggs": "Eggs",
    "fish": "Fish",
    "shellfish": "Shellfish",
    "sesame": "Sesame"
}


def display_name(allergen):
    return ALLERGEN_NAMES.get(
        allergen,
        str(allergen).replace("_", " ").title()
    )


def display_list(items):
    if items:
        for item in items:
            if str(item) in ALLERGEN_NAMES:
                st.write("• " + display_name(item))
            else:
                st.write("• " + str(item))
    else:
        st.write("No matching information identified.")


# OCR

def perform_ocr(image):
    try:
        return extract_text(image)
    except Exception as error:
        st.error(f"OCR Error: {error}")
        return ""


# FOOD LABEL ANALYSIS

def analyze_food_label(text, product_name):

    cleaned_text = clean_text(text)

    ingredients = extract_ingredients(text)

    allergens = detect_allergens(text)

    evidence = get_allergen_evidence(text)

    profile = create_profile(st.session_state.profile)

    personal_risks = check_personal_risk(
        allergens,
        profile
    )

    direct = extract_contains_statements(text)

    precautionary = extract_precautionary_statements(text)

    return {
        "id": str(uuid.uuid4())[:8],
        "product": product_name,
        "ingredients": ingredients,
        "allergens": allergens,
        "evidence": evidence,
        "personal_risks": personal_risks,
        "direct": direct,
        "precautionary": precautionary,
        "ocr_text": text,
        "cleaned_text": cleaned_text,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M")
    }


# SAVE ANALYSIS

def save_analysis(result):

    save_history(
        result["product"],
        result["allergens"],
        result["personal_risks"]
    )

    product_key = (
        result["product"] + " (" + result["id"] + ")"
    )

    st.session_state.products[product_key] = {
        "product_name": result["product"],
        "allergens": result["allergens"],
        "ingredients": result["ingredients"],
        "contains": result["direct"],
        "warnings": result["precautionary"],
        "personal_risks": result["personal_risks"]
    }

    st.session_state.last_result = result
    st.session_state.ocr_text = result["ocr_text"]
    st.session_state.product_name = result["product"]
    st.session_state.scan_count += 1


# DISPLAY RESULTS

def display_results(result):

    st.markdown("---")

    st.subheader("🧠 Recognized Label Text")

    st.text_area(
        "Recognized text",
        value=result["ocr_text"],
        height=150,
        disabled=True,
        key="result_ocr_" + result["id"]
    )

    st.subheader("🥬 Extracted Ingredients")

    if result["ingredients"]:
        for ingredient in result["ingredients"]:
            st.write("• " + str(ingredient))
    else:
        st.warning("No ingredients were extracted.")

    st.subheader("⚠️ Allergen Detection")

    if result["allergens"]:
        for allergen in result["allergens"]:

            st.markdown(f"**🔴 {display_name(allergen)}**")

            matched = result["evidence"].get(allergen, [])

            if matched:
                st.write("Matched terms: " + ", ".join(matched))
    else:
        st.success("No matching allergen terms were identified.")

    st.subheader("👤 Personalized Risk Screening")

    if result["personal_risks"]:
        for allergen in result["personal_risks"]:
            st.error(
                f"Personal Profile Match: {display_name(allergen)}"
            )
    else:
        st.info("No detected allergens matched your selected profile.")

    st.subheader("🔴 Direct Contains Statements")

    if result["direct"]:
        for statement in result["direct"]:
            st.write("• " + str(statement))
    else:
        st.write("No direct contains statement identified.")

    st.subheader("🟠 Precautionary Statements")

    if result["precautionary"]:
        for statement in result["precautionary"]:
            st.write("• " + str(statement))
    else:
        st.write("No precautionary statement identified.")

    st.caption(
        "This is a keyword-based screening result, "
        "not a guarantee that a product is allergen-free."
    )


# SIDEBAR NAVIGATION

st.sidebar.markdown("# 🥗 FoodGuard AI")

st.sidebar.caption(
    "Intelligent Food Safety Assistant"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "AI Food Scanner",
        "Allergen Profile",
        "Product Comparison",
        "Disease-Based Nutrition",
        "Scan History",
        "ML Model Training",
        "About Project"
    ]
)

st.sidebar.markdown("---")

st.sidebar.info(
    "Analyze food labels, identify possible allergens "
    "and compare scanned products."
)
