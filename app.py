
import streamlit as st
import pandas as pd
import uuid
from datetime import datetime
from PIL import Image

from modules.nutrition_analyzer import (
    extract_nutrition,
    analyze_health_conditions
)

from modules.text_cleaner import clean_text
from modules.product_comparison import compare_products
from utils.history import save_history, load_history


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Smart FoodGuard AI",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #effff5, #edf5ff);
}

.main-title {
    font-size: 40px;
    font-weight: 800;
    color: #087f5b;
    text-align: center;
}

.sub-title {
    text-align: center;
    color: #526b60;
    font-size: 17px;
    margin-bottom: 25px;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 15px;
    border: 1px solid #d9eee2;
}

div.stButton > button {
    background: linear-gradient(90deg, #079669, #087f8c);
    color: white;
    border-radius: 10px;
    border: none;
    font-weight: 600;
    padding: 10px 20px;
}

.section-heading {
    color: #087f5b;
    font-weight: 700;
}

.footer {
    text-align: center;
    color: #557366;
    padding: 20px;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

defaults = {
    "profile": [],
    "health_conditions": [],
    "products": {},
    "last_result": None,
    "ocr_text": "",
    "product_name": "",
    "scan_count": 0,
    "corrected_ocr_text": ""
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------------------------
# ALLERGEN NAMES
# --------------------------------------------------

ALLERGEN_NAMES = {
    "milk": "Milk",
    "peanuts": "Peanuts",
    "tree_nuts": "Tree Nuts",
    "soy": "Soy",
    "wheat": "Wheat / Gluten",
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
            st.write("• " + display_name(item))
    else:
        st.write("No matching information identified.")


# --------------------------------------------------
# OCR ENGINE
# --------------------------------------------------

def perform_ocr(image):
    try:
        from modules.ocr_engine import extract_text
        return extract_text(image)
    except Exception as error:
        st.error(f"OCR Error: {error}")
        return ""


# --------------------------------------------------
# FOOD LABEL ANALYSIS
# --------------------------------------------------

def analyze_food_label(text, product_name):

    from modules.hybrid_analyzer import analyze_label

    cleaned_text = clean_text(text)

    # Hybrid allergen analysis
    allergen_analysis = analyze_label(
        text,
        st.session_state.profile
    )

    # Nutrition extraction
    nutrition = extract_nutrition(text)

    # Health-condition screening
    health_screening = analyze_health_conditions(
        nutrition,
        st.session_state.health_conditions
    )

    # Keep compatibility with existing evidence display
    evidence = {
        allergen: details["matched_terms"]
        for allergen, details
        in allergen_analysis["evidence"].items()
    }

    result = {
        "id": str(uuid.uuid4())[:8],
        "product": product_name,

        "ingredients": allergen_analysis["ingredients"],

        "allergens": allergen_analysis["allergens"],

        "evidence": evidence,

        "hybrid_evidence": allergen_analysis["evidence"],

        "personal_risks": allergen_analysis["personal_risks"],

        "screening": allergen_analysis["screening"],

        "direct": allergen_analysis["direct"],

        "precautionary": allergen_analysis["precautionary"],

        "nutrition": nutrition,

        "health_screening": health_screening,

        "selected_health_conditions":
            st.session_state.health_conditions.copy(),

        "ocr_text": text,

        "cleaned_text": cleaned_text,

        "date": datetime.now().strftime("%Y-%m-%d %H:%M")
    }

    return result


# --------------------------------------------------
# SAVE ANALYSIS
# --------------------------------------------------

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


# --------------------------------------------------
# DISPLAY ALLERGEN RESULTS
# --------------------------------------------------

def display_allergen_results(result):

    st.subheader("🥗 Extracted Ingredients")

    ingredients = result.get("ingredients", [])

    if ingredients:
        st.write(", ".join(ingredients))
    else:
        st.warning(
            "No ingredients could be extracted. "
            "Check the recognized text."
        )

    st.subheader("⚠️ Allergen Detection")

    allergens = result.get("allergens", [])

    if allergens:

        for allergen in allergens:

            st.warning(f"Detected: {display_name(allergen)}")

            details = result.get(
                "hybrid_evidence", {}
            ).get(allergen, {})

            matched_terms = details.get(
                "matched_terms",
                result.get("evidence", {}).get(allergen, [])
            )

            if matched_terms:
                st.write(
                    "**Matched terms:**",
                    ", ".join(matched_terms)
                )

            methods = details.get("methods", [])

            if methods:
                st.caption(
                    "Detection method: " + ", ".join(methods)
                )

            if details.get("direct_contains"):
                st.info(
                    "This allergen appears in a direct Contains declaration."
                )

            if details.get("precautionary_warning"):
                st.info(
                    "This allergen appears in a precautionary warning."
                )

    else:
        st.success(
            "No matching allergens were detected in the scanned text."
        )

    st.subheader("👤 Personalized Allergen Screening")

    personal_risks = result.get("personal_risks", [])

    screening = result.get("screening", {})

    if personal_risks:

        for allergen in personal_risks:

            st.error(
                "Your allergen profile matches: "
                + display_name(allergen)
            )

            details = screening.get(allergen, {})

            if details:
                st.write(
                    "**Screening result:**",
                    details.get("level", "Detected match")
                )

                st.write(
                    "**Reason:**",
                    details.get("reason", "")
                )

    else:
        st.success(
            "No detected allergens matched your selected profile."
        )

    st.subheader("📌 Direct Contains Statements")

    direct = result.get("direct", [])

    if direct:
        for statement in direct:
            st.write("•", statement)
    else:
        st.write("No direct Contains statement was identified.")

    st.subheader("⚠️ Precautionary Statements")

    precautionary = result.get("precautionary", [])

    if precautionary:
        for statement in precautionary:
            st.write("•", statement)
    else:
        st.write("No precautionary statement was identified.")


# --------------------------------------------------
# DISPLAY NUTRITION RESULTS
# --------------------------------------------------

def display_nutrition_results(result):

    st.markdown("---")

    st.subheader("🧪 Nutrition Intelligence")

    nutrition = result.get("nutrition", {})

    if nutrition:

        st.success(
            f"Detected {len(nutrition)} nutritional values."
        )

        nutrition_rows = []

        for nutrient, details in nutrition.items():

            nutrition_rows.append({
                "Nutrient": nutrient,
                "Value": details.get("value"),
                "Unit": details.get("unit")
            })

        nutrition_df = pd.DataFrame(nutrition_rows)

        st.dataframe(
            nutrition_df,
            use_container_width=True,
            hide_index=True
        )

        # Nutrient chart
        numeric_nutrients = {
            name: details["value"]
            for name, details in nutrition.items()
            if isinstance(details.get("value"), (int, float))
        }

        if numeric_nutrients:
            st.subheader("📊 Nutritional Values Chart")

            chart_df = pd.DataFrame(
                list(numeric_nutrients.items()),
                columns=["Nutrient", "Value"]
            ).set_index("Nutrient")

            st.bar_chart(chart_df)

    else:

        st.warning(
            "No nutritional values were recognized. "
            "Try a clearer image of the nutrition facts table."
        )

    st.markdown("---")

    st.subheader("🏥 Health Condition-Based Screening")

    conditions = result.get(
        "selected_health_conditions", []
    )

    health_screening = result.get(
        "health_screening", {}
    )

    if not conditions:

        st.info(
            "No health screening preferences selected. "
            "You can select them in the Allergen Profile section."
        )

    else:

        for condition in conditions:

            with st.expander(
                "🔎 " + condition,
                expanded=True
            ):

                details = health_screening.get(
                    condition, {}
                )

                if "message" in details:

                    st.warning(details["message"])

                elif details:

                    st.write(
                        "Relevant nutritional information found:"
                    )

                    for nutrient, value in details.items():

                        st.write(
                            f"**{nutrient}:** "
                            f"{value['value']} {value['unit']}"
                        )

                else:

                    st.info(
                        "No relevant nutrient information was found."
                    )

    st.caption(
        "This feature highlights nutrients relevant to selected "
        "health conditions. It does not diagnose disease or "
        "determine whether a food is medically suitable. "
        "Nutrient units, serving sizes and the original label "
        "must be checked before interpreting the values."
    )


# --------------------------------------------------
# DISPLAY COMPLETE RESULTS
# --------------------------------------------------

def display_results(result):

    st.subheader("🧠 Recognized Label Text")

    st.text_area(
        "OCR extracted text",
        value=result.get("ocr_text", ""),
        height=150,
        disabled=True,
        key="display_ocr_" + result["id"]
    )

    display_allergen_results(result)

    display_nutrition_results(result)

    st.markdown("---")

    st.info(
        "Smart FoodGuard AI provides informational food-label "
        "screening. OCR and keyword matching may miss information "
        "or produce incorrect matches. Always verify the original "
        "packaging and consult a qualified professional about "
        "allergy or medical decisions."
    )


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.markdown("# 🥗 FoodGuard AI")

st.sidebar.caption(
    "Intelligent Food Safety and Nutrition Assistant"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "AI Food Scanner",
        "Allergen Profile",
        "Product Comparison",
        "Scan History",
        "About Project"
    ]
)

st.sidebar.markdown("---")

st.sidebar.info(
    "Scan food labels, identify possible allergens "
    "and examine nutritional information."
)


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if page == "Dashboard":

    st.markdown(
        "<div class='main-title'>🥗 Smart FoodGuard AI</div>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<div class='sub-title'>"
        "Intelligent Food Ingredient Analysis, "
        "Nutrition Detection and Personalized Screening"
        "</div>",
        unsafe_allow_html=True
    )

    history = load_history()

    if not isinstance(history, list):
        history = []

    col1, col2, col3 = st.columns(3)

    col1.metric("📸 Total Scans", len(history))

    col2.metric(
        "⚠️ Saved Allergens",
        len(st.session_state.profile)
    )

    col3.metric(
        "🔍 Scanned Products",
        len(st.session_state.products)
    )

    st.markdown("---")

    st.subheader("✨ Welcome to Smart FoodGuard AI")

    st.write(
        "Smart FoodGuard AI is an intelligent food label "
        "analysis application. It uses OCR, hybrid allergen "
        "matching and nutritional information extraction "
        "to help users understand food labels."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📸 AI Food Scanner")
        st.write(
            "Upload or capture food label images "
            "and extract their text."
        )

    with col2:
        st.markdown("### ⚠️ Allergen Detection")
        st.write(
            "Identify possible allergens using "
            "ingredient names and synonyms."
        )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🧪 Nutrition Intelligence")
        st.write(
            "Extract potassium, calcium, sodium, "
            "iron, sugar, protein and other nutrients."
        )

    with col2:
        st.markdown("### 🏥 Health Screening")
        st.write(
            "Highlight nutritional information relevant "
            "to selected health conditions."
        )

    st.markdown("---")

    st.subheader("📋 Recent Activity")

    if history:

        recent = pd.DataFrame(history).tail(5)

        st.dataframe(
            recent,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No scans available. Start by scanning a food label."
        )


# --------------------------------------------------
# AI FOOD SCANNER
# --------------------------------------------------

elif page == "AI Food Scanner":

    st.title("📸 Intelligent Food Label Scanner")

    st.write(
        "Upload a food label or capture it using your camera."
    )

    product_name = st.text_input(
        "Product Name",
        value=st.session_state.product_name,
        placeholder="Example: Instant Noodles",
        key="scanner_product_name"
    )

    uploaded_file = st.file_uploader(
        "📁 Upload Food Label",
        type=["jpg", "jpeg", "png"],
        key="food_label_upload"
    )

    camera_image = st.camera_input(
        "📷 Use Camera",
        key="food_label_camera"
    )

    image_file = uploaded_file or camera_image

    if image_file:

        try:

            image = Image.open(image_file).convert("RGB")

            st.subheader("Selected Food Label")

            st.image(
                image,
                use_container_width=True
            )

            if st.button(
                "🔍 Analyze Food Label",
                use_container_width=True,
                key="analyze_food_button"
            ):

                with st.spinner(
                    "Analyzing food label using OCR and hybrid AI..."
                ):

                    extracted_text = perform_ocr(image)

                if extracted_text.strip():

                    result = analyze_food_label(
                        extracted_text,
                        product_name.strip() or "Unnamed Product"
                    )

                    save_analysis(result)

                    st.session_state.corrected_ocr_text = extracted_text

                    st.success(
                        "Food label analysis completed!"
                    )

                    st.rerun()

                else:

                    st.error(
                        "No text was recognized. "
                        "Try a clearer image with better lighting."
                    )

        except Exception as error:

            st.error(
                f"Unable to process image: {error}"
            )

    if st.session_state.last_result:

        display_results(
            st.session_state.last_result
        )

    st.markdown("---")

    st.subheader("✏️ Correct OCR Text Manually")

    st.write(
        "If OCR has misread the label, correct the text "
        "below and analyze it again."
    )

    corrected_text = st.text_area(
        "Edit recognized text",
        height=180,
        key="corrected_ocr_text"
    )

    if st.button(
        "🔄 Recheck Corrected Text",
        use_container_width=True,
        key="recheck_corrected_text"
    ):

        if corrected_text.strip():

            corrected_product = (
                product_name.strip()
                or st.session_state.product_name
                or "Corrected Product"
            )

            result = analyze_food_label(
                corrected_text,
                corrected_product
            )

            save_analysis(result)

            st.success(
                "Corrected text analyzed successfully!"
            )

            st.rerun()

        else:

            st.warning(
                "Please enter some label text first."
            )


# --------------------------------------------------
# ALLERGEN AND HEALTH PROFILE
# --------------------------------------------------

elif page == "Allergen Profile":

    st.title("👤 Personal Health and Allergen Profile")

    st.subheader("⚠️ Allergen Preferences")

    st.write(
        "Select allergens you want the application "
        "to screen for."
    )

    selected = st.multiselect(
        "Select your allergens",
        options=list(ALLERGEN_NAMES.keys()),
        default=st.session_state.profile,
        format_func=display_name,
        key="profile_selection"
    )

    st.markdown("---")

    st.subheader("🏥 Health Screening Preferences")

    st.write(
        "Select health conditions to view relevant "
        "nutritional information from food labels."
    )

    selected_conditions = st.multiselect(
        "Select health screening preferences",
        [
            "Diabetes",
            "Hypertension",
            "Kidney Disease",
            "Bone Health"
        ],
        default=st.session_state.health_conditions,
        key="health_condition_selection"
    )

    if st.button(
        "💾 Save My Profile",
        use_container_width=True
    ):

        st.session_state.profile = selected

        st.session_state.health_conditions = selected_conditions

        st.success(
            "Your allergen and health screening preferences have been saved!"
        )

    st.markdown("---")

    st.subheader("Your Saved Allergen Profile")

    if st.session_state.profile:

        for allergen in st.session_state.profile:
            st.write("⚠️ " + display_name(allergen))

    else:
        st.info("No allergens selected.")

    st.subheader("Your Saved Health Preferences")

    if st.session_state.health_conditions:

        for condition in st.session_state.health_conditions:
            st.write("🏥 " + condition)

    else:
        st.info("No health screening preferences selected.")


# --------------------------------------------------
# PRODUCT COMPARISON
# --------------------------------------------------

elif page == "Product Comparison":

    st.title("🔍 Food Product Comparison")

    st.write(
        "Compare two scanned products using detected allergens, "
        "direct declarations and precautionary warnings."
    )

    products = st.session_state.products

    if len(products) < 2:

        st.info(
            "Scan at least two products before comparing them."
        )

    else:

        product_names = list(products.keys())

        col1, col2 = st.columns(2)

        with col1:

            first = st.selectbox(
                "Select Product 1",
                product_names,
                format_func=lambda x: x.rsplit(" (", 1)[0],
                key="product1"
            )

        with col2:

            second = st.selectbox(
                "Select Product 2",
                product_names,
                index=1,
                format_func=lambda x: x.rsplit(" (", 1)[0],
                key="product2"
            )

        if st.button(
            "🔍 Compare Products",
            use_container_width=True
        ):

            if first == second:

                st.warning(
                    "Please select two different products."
                )

            else:

                comparison = compare_products(
                    products[first],
                    products[second]
                )

                st.subheader("📊 Product Overview")

                col1, col2 = st.columns(2)

                with col1:

                    st.markdown("### 🥗 Product 1")

                    st.write(comparison["Product 1"])

                    st.write("**Detected Allergens**")

                    display_list(
                        products[first]["allergens"]
                    )

                with col2:

                    st.markdown("### 🥗 Product 2")

                    st.write(comparison["Product 2"])

                    st.write("**Detected Allergens**")

                    display_list(
                        products[second]["allergens"]
                    )

                st.markdown("---")

                st.subheader("⚠️ Allergen Comparison")

                col1, col2, col3 = st.columns(3)

                with col1:

                    st.markdown("**Common Allergens**")

                    display_list(
                        comparison["Common Allergens"]
                    )

                with col2:

                    st.markdown("**Unique to Product 1**")

                    display_list(
                        comparison["Unique to Product 1"]
                    )

                with col3:

                    st.markdown("**Unique to Product 2**")

                    display_list(
                        comparison["Unique to Product 2"]
                    )

                st.markdown("---")

                st.subheader("🔴 Contains Statement Comparison")

                col1, col2 = st.columns(2)

                with col1:

                    st.markdown("**Common Declarations**")

                    display_list(
                        comparison["Common Contains Statements"]
                    )

                    st.markdown("**Only in Product 1**")

                    display_list(
                        comparison["Contains Statements Only in Product 1"]
                    )

                with col2:

                    st.markdown("**Only in Product 2**")

                    display_list(
                        comparison["Contains Statements Only in Product 2"]
                    )

                st.markdown("---")

                st.subheader("🟠 Precautionary Warning Comparison")

                col1, col2 = st.columns(2)

                with col1:

                    st.markdown("**Common Warnings**")

                    display_list(
                        comparison["Common Precautionary Warnings"]
                    )

                    st.markdown("**Only in Product 1**")

                    display_list(
                        comparison["Warnings Only in Product 1"]
                    )

                with col2:

                    st.markdown("**Only in Product 2**")

                    display_list(
                        comparison["Warnings Only in Product 2"]
                    )

                st.markdown("---")

                st.subheader("👤 Personalized Risk Comparison")

                col1, col2 = st.columns(2)

                with col1:

                    st.markdown("**Product 1 Personal Risks**")

                    display_list(
                        comparison["Personal Risks Only in Product 1"]
                    )

                with col2:

                    st.markdown("**Product 2 Personal Risks**")

                    display_list(
                        comparison["Personal Risks Only in Product 2"]
                    )

                st.warning(
                    "Comparison results are based on OCR and keyword "
                    "matching. Fewer detected matches do not mean a "
                    "product is safer. Verify the original packaging."
                )


# --------------------------------------------------
# SCAN HISTORY
# --------------------------------------------------

elif page == "Scan History":

    st.title("📋 Food Scan History")

    history = load_history()

    if history:

        df = pd.DataFrame(history)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "⬇️ Download Scan History",
            data=csv,
            file_name="foodguard_scan_history.csv",
            mime="text/csv"
        )

    else:

        st.info(
            "No scan history available. "
            "Start scanning food labels to build your history."
        )


# --------------------------------------------------
# ABOUT PROJECT
# --------------------------------------------------

elif page == "About Project":

    st.title("ℹ️ About Smart FoodGuard AI")

    st.write(
        "Smart FoodGuard AI is an intelligent food label "
        "analysis system designed to identify possible allergens "
        "and extract nutritional information from food packets."
    )

    st.subheader("🚀 Technologies Used")

    technologies = [
        "Python",
        "Streamlit",
        "Tesseract OCR",
        "OpenCV",
        "Pandas",
        "NumPy",
        "RapidFuzz",
        "Regular Expressions",
        "JSON"
    ]

    for technology in technologies:
        st.write("• " + technology)

    st.subheader("⚙️ Main Modules")

    modules = {
        "OCR Engine":
            "Extracts text from food label images.",

        "Image Preprocessing":
            "Improves image quality before OCR.",

        "Hybrid Allergen Analyzer":
            "Uses allergen synonyms, exact matching and fuzzy OCR matching.",

        "Nutrition Analyzer":
            "Extracts nutritional values such as sodium, potassium, calcium and iron.",

        "Health Screening":
            "Highlights nutrients relevant to selected health conditions.",

        "Personal Profile":
            "Checks detected allergens against selected user preferences.",

        "Product Comparison":
            "Compares allergens, declarations and warnings.",

        "Scan History":
            "Stores previous scan records."
    }

    for name, description in modules.items():

        with st.expander(name):
            st.write(description)

    st.markdown("---")

    st.subheader("📌 Project Disclaimer")

    st.warning(
        "This application is an informational food-label screening "
        "assistant. It does not diagnose diseases or replace medical "
        "advice. OCR can misread text, and allergen or nutrition "
        "matching may produce incorrect results. Always verify "
        "the original packaging and consult qualified professionals."
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")

st.markdown(
    """
    <div class="footer">
        🥗 <b>Smart FoodGuard AI</b><br>
        Intelligent Food Ingredient Analysis, Nutrition Detection
        and Personalized Screening<br>
        AI & ML Mini Project
    </div>
    """,
    unsafe_allow_html=True
)
