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
# ==========================================
# 1. DASHBOARD
# ==========================================

if page == "Dashboard":

    st.title("🥗 Smart FoodGuard AI")

    st.markdown(
        "### Intelligent Food Ingredient Analysis & Personalized Allergen Risk Screening System"
    )

    st.markdown(
        "AI • Machine Learning • OCR • NLP"
    )

    st.markdown("---")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Total Scans",
            st.session_state.scan_count
        )

    with col2:
        st.metric(
            "Products Compared",
            len(st.session_state.products)
        )

    with col3:
        st.metric(
            "Saved Allergen Profiles",
            len(st.session_state.profile)
        )

    st.markdown("---")

    st.subheader("✨ Platform Features")

    c1, c2 = st.columns(2)

    with c1:
        st.markdown("### 📷 AI Food Scanner")
        st.write(
            "Upload or capture food labels and extract "
            "ingredient information using OCR."
        )

        st.markdown("### ⚠️ Allergen Detection")
        st.write(
            "Identify possible allergens and relevant "
            "contains and precautionary statements."
        )

        st.markdown("### 👤 Personalized Screening")
        st.write(
            "Compare detected allergens with your "
            "selected allergen profile."
        )

    with c2:
        st.markdown("### 📊 Product Comparison")
        st.write(
            "Compare scanned products based on detected "
            "allergens and warnings."
        )

        st.markdown("### 🥗 Nutrition Analysis")
        st.write(
            "Extract available nutrition information "
            "and review selected health-related nutrients."
        )

        st.markdown("### 🤖 Machine Learning")
        st.write(
            "Classify food-label statements into "
            "CONTAINS, PRECAUTIONARY and OTHER categories."
        )

    st.markdown("---")

    st.subheader("🔄 How Smart FoodGuard AI Works")

    st.write(
        "1. Upload or capture a food product label."
    )
    st.write(
        "2. OCR extracts the printed label text."
    )
    st.write(
        "3. NLP processes and cleans the extracted text."
    )
    st.write(
        "4. Allergen detection identifies possible allergens."
    )
    st.write(
        "5. Personal profile screening checks selected allergens."
    )
    st.write(
        "6. Results are displayed for review and comparison."
    )

    st.markdown("---")

    st.info(
        "Always verify the original food packaging. "
        "This application is an informational screening assistant "
        "and does not replace professional medical advice."
    )


# ==========================================
# 2. AI FOOD SCANNER
# ==========================================

elif page == "AI Food Scanner":

    st.title("📷 AI Food Label Scanner")

    st.write(
        "Upload a food label image or capture one using your camera."
    )

    product_name = st.text_input(
        "Enter Product Name",
        placeholder="Example: Chocolate Biscuit"
    )

    upload_col, camera_col = st.columns(2)

    with upload_col:

        st.subheader("📁 Upload Food Label")

        uploaded_file = st.file_uploader(
            "Choose an image",
            type=["jpg", "jpeg", "png"],
            key="food_upload"
        )

        if uploaded_file is not None:

            uploaded_image = Image.open(uploaded_file).convert("RGB")

            st.image(
                uploaded_image,
                caption="Uploaded Food Label",
                use_container_width=True
            )

    with camera_col:

        st.subheader("📸 Capture Using Camera")

        camera_image = st.camera_input(
            "Take a picture of the food label",
            key="food_camera"
        )

        if camera_image is not None:

            camera_image_object = Image.open(
                camera_image
            ).convert("RGB")

            st.image(
                camera_image_object,
                caption="Captured Food Label",
                use_container_width=True
            )

    st.markdown("---")

    if st.button(
        "🔍 Analyze Food Label",
        use_container_width=True
    ):

        selected_image = None

        if uploaded_file is not None:
            selected_image = Image.open(
                uploaded_file
            ).convert("RGB")

        elif camera_image is not None:
            selected_image = Image.open(
                camera_image
            ).convert("RGB")

        if selected_image is None:

            st.warning(
                "Please upload an image or capture a food label first."
            )

        else:

            with st.spinner(
                "AI is analyzing the food label..."
            ):

                extracted_text = perform_ocr(selected_image)

            if not extracted_text.strip():

                st.error(
                    "No readable text detected. "
                    "Please upload a clearer image."
                )

            else:

                final_product_name = (
                    product_name.strip()
                    if product_name.strip()
                    else "Unnamed Product"
                )

                result = analyze_food_label(
                    extracted_text,
                    final_product_name
                )

                save_analysis(result)

                st.success(
                    "Food label analysis completed!"
                )

                display_results(result)

    # MANUAL OCR CORRECTION

    st.markdown("---")

    st.subheader("✏️ Correct OCR Text Manually")

    st.write(
        "If OCR does not recognize some words correctly, "
        "you can enter the corrected label text below."
    )

    corrected_text = st.text_area(
        "Enter or correct food label text",
        value=st.session_state.ocr_text,
        height=180,
        key="manual_ocr_text"
    )

    corrected_product = st.text_input(
        "Product Name for Manual Analysis",
        value="Corrected Product",
        key="manual_product_name"
    )

    if st.button(
        "Analyze Corrected Text",
        use_container_width=True
    ):

        if not corrected_text.strip():

            st.warning("Please enter food label text.")

        else:

            result = analyze_food_label(
                corrected_text,
                corrected_product
            )

            save_analysis(result)

            st.success(
                "Corrected text analyzed successfully!"
            )

            display_results(result)


# ==========================================
# 3. ALLERGEN PROFILE
# ==========================================

elif page == "Allergen Profile":

    st.title("👤 Personalized Allergen Profile")

    st.write(
        "Select the allergens you want the application "
        "to check when analyzing food products."
    )

    allergen_options = list(ALLERGEN_NAMES.keys())

    selected_profile = st.multiselect(
        "Select Your Allergens",
        options=allergen_options,
        format_func=display_name,
        default=st.session_state.profile
    )

    if st.button(
        "💾 Save Allergen Profile",
        use_container_width=True
    ):

        st.session_state.profile = selected_profile

        st.success(
            "Your allergen profile has been updated!"
        )

    st.markdown("---")

    st.subheader("📋 Current Allergen Profile")

    if st.session_state.profile:

        for allergen in st.session_state.profile:

            st.markdown(
                f"🔴 **{display_name(allergen)}**"
            )

    else:

        st.info(
            "No allergens selected. "
            "Select allergens above to enable personalized screening."
        )

    st.caption(
        "Your profile is used for screening within the current app session."
    )


# ==========================================
# 4. PRODUCT COMPARISON
# ==========================================

elif page == "Product Comparison":

    st.title("📊 Food Product Comparison")

    st.write(
        "Compare two or more scanned food products "
        "based on their detected allergens and warnings."
    )

    products = st.session_state.products

    if len(products) < 2:

        st.warning(
            "Please scan at least two different products "
            "before using product comparison."
        )

    else:

        product_names = list(products.keys())

        col1, col2 = st.columns(2)

        with col1:

            product1 = st.selectbox(
                "Select First Product",
                product_names,
                key="comparison_product_1"
            )

        with col2:

            product2_options = [
                name for name in product_names
                if name != product1
            ]

            product2 = st.selectbox(
                "Select Second Product",
                product2_options,
                key="comparison_product_2"
            )

        if st.button(
            "⚖️ Compare Products",
            use_container_width=True
        ):

            comparison = compare_products(
                products[product1],
                products[product2]
            )

            st.markdown("---")

            st.subheader("📋 Comparison Results")

            st.write(f"**Product 1:** {product1}")
            st.write(f"**Product 2:** {product2}")

            if isinstance(comparison, dict):

                for key, value in comparison.items():

                    st.markdown(
                        f"### {str(key).replace('_', ' ').title()}"
                    )

                    if isinstance(value, (list, tuple, set)):

                        display_list(value)

                    else:

                        st.write(value)

            else:

                st.write(comparison)

            st.markdown("---")

            st.subheader("🔎 Individual Product Details")

            detail1, detail2 = st.columns(2)

            with detail1:

                st.markdown("### Product 1")

                st.write("**Detected Allergens**")

                display_list(
                    products[product1].get("allergens", [])
                )

                st.write("**Personal Risk Matches**")

                display_list(
                    products[product1].get("personal_risks", [])
                )

            with detail2:

                st.markdown("### Product 2")

                st.write("**Detected Allergens**")

                display_list(
                    products[product2].get("allergens", [])
                )

                st.write("**Personal Risk Matches**")

                display_list(
                    products[product2].get("personal_risks", [])
                )
                # ==========================================
# 5. DISEASE-BASED NUTRITION ANALYSIS
# ==========================================

elif page == "Disease-Based Nutrition":

    st.title("🥗 Disease-Based Nutrition Analysis")

    st.write(
        "Extract nutrition information from food labels "
        "and review nutrients relevant to selected health conditions."
    )

    st.markdown("---")

    st.subheader("📷 Upload Nutrition Label")

    nutrition_file = st.file_uploader(
        "Upload nutrition label image",
        type=["jpg", "jpeg", "png"],
        key="nutrition_upload"
    )

    if nutrition_file is not None:

        nutrition_image = Image.open(
            nutrition_file
        ).convert("RGB")

        st.image(
            nutrition_image,
            caption="Nutrition Label",
            use_container_width=True
        )

        if st.button("Extract Nutrition Information"):

            with st.spinner("Extracting nutrition information..."):

                nutrition_text = perform_ocr(nutrition_image)

            if nutrition_text.strip():

                st.session_state.nutrition_results = extract_nutrition(
                    nutrition_text
                )

                st.success("Nutrition information extracted!")

                st.text_area(
                    "Recognized Nutrition Text",
                    nutrition_text,
                    height=150
                )

            else:

                st.warning(
                    "No readable nutrition information detected."
                )

    st.markdown("---")

    st.subheader("✏️ Manual Nutrition Text Input")

    manual_nutrition_text = st.text_area(
        "Enter nutrition label text",
        placeholder=(
            "Example:\n"
            "Energy 120 kcal\n"
            "Carbohydrates 25 g\n"
            "Total Sugars 10 g\n"
            "Protein 3 g\n"
            "Sodium 150 mg"
        ),
        height=150,
        key="manual_nutrition_input"
    )

    if st.button("Analyze Nutrition Text"):

        if manual_nutrition_text.strip():

            st.session_state.nutrition_results = extract_nutrition(
                manual_nutrition_text
            )

            st.success("Nutrition analysis completed!")

        else:

            st.warning("Please enter nutrition information.")

    nutrition = st.session_state.nutrition_results

    if nutrition:

        st.markdown("---")

        st.subheader("📊 Extracted Nutrition Values")

        nutrition_rows = []

        for nutrient, details in nutrition.items():

            nutrition_rows.append({
                "Nutrient": nutrient.replace("_", " ").title(),
                "Value": details["value"],
                "Unit": details["unit"]
            })

        nutrition_df = pd.DataFrame(nutrition_rows)

        st.dataframe(
            nutrition_df,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("---")

        st.subheader("🏥 Health Condition Analysis")

        condition = st.selectbox(
            "Select Health Condition",
            [
                "Diabetes",
                "Hypertension",
                "Kidney Disease",
                "Bone Health"
            ]
        )

        if st.button("Analyze Selected Condition"):

            result = analyze_health_conditions(
                nutrition,
                condition
            )

            st.session_state["health_analysis"] = result

        health_result = st.session_state.get("health_analysis")

        if (
            health_result
            and health_result.get("condition") == condition
        ):

            st.info(health_result["description"])

            for nutrient, details in health_result["nutrients"].items():

                st.markdown(
                    f"**{nutrient.replace('_', ' ').title()}**"
                )

                if details["value"] is not None:

                    st.metric(
                        nutrient.replace("_", " ").title(),
                        f"{details['value']} {details['unit']}"
                    )

                else:

                    st.warning(
                        f"{nutrient.replace('_', ' ').title()} "
                        "was not found on the recognized label."
                    )

        st.markdown("---")

        st.subheader("🍽️ Serving Size Calculator")

        serving_size = st.number_input(
            "Original label serving size (in grams)",
            min_value=1.0,
            value=100.0,
            step=1.0
        )

        eating_size = st.number_input(
            "Your selected serving size (in grams)",
            min_value=1.0,
            value=50.0,
            step=1.0
        )

        if st.button("Calculate Nutrition for My Serving"):

            multiplier = eating_size / serving_size

            scaled_nutrition = calculate_serving_values(
                nutrition,
                multiplier
            )

            st.subheader("📈 Nutrition for Selected Serving")

            scaled_rows = []

            for nutrient, details in scaled_nutrition.items():

                scaled_rows.append({
                    "Nutrient": nutrient.replace("_", " ").title(),
                    "Amount": details["value"],
                    "Unit": details["unit"]
                })

            st.dataframe(
                pd.DataFrame(scaled_rows),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Calculated values are estimates based on the "
                "entered serving-size ratio and extracted label values."
            )

    else:

        st.info(
            "Upload a nutrition label or enter nutrition text "
            "to begin analysis."
        )

    st.markdown("---")

    st.warning(
        "This feature provides informational nutrition screening only. "
        "It does not diagnose, treat or manage medical conditions. "
        "Follow your healthcare professional's dietary advice."
    )


# ==========================================
# 6. SCAN HISTORY
# ==========================================

elif page == "Scan History":

    st.title("📜 Food Scanning History")

    st.write(
        "View previously saved food product scan records."
    )

    try:

        history = load_history()

        if history is not None and len(history) > 0:

            if isinstance(history, pd.DataFrame):

                history_df = history

            else:

                history_df = pd.DataFrame(history)

            st.subheader("📊 Saved Scan Records")

            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True
            )

            csv_data = history_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                label="⬇️ Download Scan History as CSV",
                data=csv_data,
                file_name="foodguard_scan_history.csv",
                mime="text/csv"
            )

        else:

            st.info(
                "No scan history available. "
                "Analyze a food product to create a record."
            )

    except Exception as error:

        st.error(
            f"Unable to load scan history: {error}"
        )


# ==========================================
# 7. MACHINE LEARNING MODEL TRAINING
# ==========================================

elif page == "ML Model Training":

    st.title("🤖 Food Label ML Classification")

    st.write(
        "Train and evaluate the machine learning model "
        "for food-label statement classification."
    )

    st.markdown("---")

    st.subheader("🧠 Classification Categories")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.markdown("### 🔴 CONTAINS")

        st.write(
            "Identifies direct allergen declarations "
            "on food labels."
        )

    with col2:

        st.markdown("### 🟠 PRECAUTIONARY")

        st.write(
            "Identifies possible cross-contamination "
            "warnings such as 'May contain'."
        )

    with col3:

        st.markdown("### 🟢 OTHER")

        st.write(
            "Identifies statements that do not belong "
            "to the first two categories."
        )

    st.markdown("---")

    st.subheader("🚀 Train Machine Learning Model")

    if st.button(
        "Train Classification Model",
        use_container_width=True
    ):

        with st.spinner("Training machine learning model..."):

            try:

                training_result = train_classifier()

                st.success("Model training completed!")

                if isinstance(training_result, dict):

                    st.session_state["training_result"] = (
                        training_result
                    )

                else:

                    st.write(training_result)

            except Exception as error:

                st.error(
                    f"Model training failed: {error}"
                )

    training_result = st.session_state.get(
        "training_result"
    )

    if isinstance(training_result, dict):

        st.markdown("---")

        st.subheader("📊 Model Evaluation")

        accuracy = training_result.get("accuracy")

        if accuracy is not None:

            st.metric(
                "Test Accuracy",
                f"{accuracy * 100:.2f}%"
                if accuracy <= 1
                else f"{accuracy:.2f}%"
            )

        report = training_result.get(
            "classification_report"
        )

        if report is not None:

            st.subheader("Classification Report")

            if isinstance(report, dict):

                st.dataframe(
                    pd.DataFrame(report).transpose(),
                    use_container_width=True
                )

            else:

                st.text(str(report))

        confusion = training_result.get(
            "confusion_matrix"
        )

        if confusion is not None:

            st.subheader("Confusion Matrix")

            st.dataframe(
                pd.DataFrame(confusion),
                use_container_width=True
            )

    st.markdown("---")

    st.subheader("🔍 Test Statement Prediction")

    test_statement = st.text_input(
        "Enter a food-label statement",
        placeholder="Example: May contain traces of peanuts"
    )

    if st.button("Predict Statement Category"):

        if test_statement.strip():

            try:

                model = load_classifier()

                prediction = predict_statement(
                    model,
                    test_statement
                )

                st.success("Prediction completed!")

                st.write("**Prediction Result:**")

                st.write(prediction)

            except Exception as error:

                st.error(
                    f"Prediction failed: {error}"
                )

        else:

            st.warning("Please enter a statement.")

    st.caption(
        "The model uses a small illustrative training dataset. "
        "Its test accuracy should not be interpreted as guaranteed "
        "real-world classification performance."
    )


# ==========================================
# 8. ABOUT PROJECT
# ==========================================

elif page == "About Project":

    st.title("ℹ️ About Smart FoodGuard AI")

    st.markdown(
        "### Intelligent Food Ingredient Analysis & "
        "Personalized Allergen Risk Screening System"
    )

    st.write(
        "Smart FoodGuard AI is an intelligent food-label "
        "screening application designed to help users understand "
        "ingredient information and identify possible allergens."
    )

    st.markdown("---")

    st.subheader("🎯 Project Objectives")

    objectives = [
        "Extract food-label information using Optical Character Recognition.",
        "Process and clean recognized ingredient text.",
        "Identify possible allergens from food ingredients.",
        "Provide personalized allergen risk screening.",
        "Classify food-label statements using machine learning.",
        "Compare multiple scanned food products.",
        "Extract available nutrition information.",
        "Provide serving-size calculations."
    ]

    for objective in objectives:

        st.write("✅ " + objective)

    st.markdown("---")

    st.subheader("🛠️ Technologies Used")

    technologies = {
        "Python": "Main programming language",
        "Streamlit": "Interactive web application",
        "EasyOCR": "Text recognition from food-label images",
        "OpenCV": "Image preprocessing",
        "Pandas": "Data handling and presentation",
        "Scikit-learn": "Machine learning classification",
        "TF-IDF": "Text feature extraction",
        "Logistic Regression": "Statement classification",
        "NLP": "Ingredient text processing"
    }

    for technology, description in technologies.items():

        st.markdown(
            f"**{technology}** — {description}"
        )

    st.markdown("---")

    st.subheader("🏗️ Project Workflow")

    workflow = [
        "Food label image input",
        "Image preprocessing",
        "OCR text extraction",
        "Text cleaning and ingredient extraction",
        "Allergen identification",
        "Personalized risk screening",
        "Machine learning statement classification",
        "Result presentation and product comparison"
    ]

    for index, step in enumerate(workflow, start=1):

        st.write(f"**{index}.** {step}")

    st.markdown("---")

    st.subheader("⚠️ Disclaimer")

    st.warning(
        "Smart FoodGuard AI is an informational screening tool. "
        "OCR and text matching may miss or incorrectly recognize "
        "ingredients and allergen statements. It cannot guarantee "
        "that a food product is safe for consumption. Always verify "
        "the original packaging and consult a qualified professional "
        "when necessary."
    )


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center; padding:12px; color:#047857;">
        <h4>🥗 Smart FoodGuard AI</h4>
        <p>Intelligent Food Ingredient Analysis & Personalized Allergen Screening</p>
        <p>AI • Machine Learning • OCR • NLP</p>
    </div>
    """,
    unsafe_allow_html=True
)
