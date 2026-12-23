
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
    analyze_health_conditions
)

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
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #f0fdf4 0%, #f8fafc 55%, #ecfdf5 100%); }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #064e3b, #047857); }
[data-testid="stSidebar"] * { color: white !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { background: rgba(255,255,255,.08); padding: 10px 14px; border-radius: 10px; margin-bottom: 6px; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background: rgba(255,255,255,.2); }
h1 { color: #065f46 !important; font-weight: 800 !important; }
h2, h3 { color: #047857 !important; font-weight: 700 !important; }
[data-testid="stMetric"] { background: white; padding: 18px; border-radius: 16px; border: 1px solid #d1fae5; box-shadow: 0 4px 14px rgba(6,78,59,.07); }
[data-testid="stMetricLabel"] { color: #64748b !important; font-weight: 600; }
[data-testid="stMetricValue"] { color: #047857 !important; font-weight: 800; }
.stButton > button { background: linear-gradient(90deg, #059669, #047857); color: white; border: 0; border-radius: 10px; padding: 10px 20px; font-weight: 700; transition: .2s; }
.stButton > button:hover { background: #065f46; color: white; border: 0; transform: translateY(-2px); }
[data-testid="stFileUploader"] { background: white; border: 2px dashed #6ee7b7; border-radius: 14px; padding: 12px; }
[data-testid="stExpander"] { background: white; border-radius: 12px; border: 1px solid #d1fae5; }
[data-testid="stDataFrame"] { border: 1px solid #d1fae5; border-radius: 12px; }
.stAlert { border-radius: 12px; }
hr { border-color: #a7f3d0; }
</style>

""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

defaults = {
    "profile": [],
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
# ALLERGEN DISPLAY NAMES
# --------------------------------------------------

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
    """Display allergen keys as names and preserve full warning statements."""
    if items:
        for item in items:
            if str(item) in ALLERGEN_NAMES:
                st.write("• " + display_name(item))
            else:
                st.write("• " + str(item))
    else:
        st.write("No matching information identified.")


# --------------------------------------------------
# IMAGE OCR
# --------------------------------------------------

def perform_ocr(image):
    try:
        return extract_text(image)

    except Exception as error:
        st.error(f"OCR Error: {error}")
        return ""


# --------------------------------------------------
# FOOD LABEL ANALYSIS
# --------------------------------------------------

def analyze_food_label(text, product_name):

    cleaned_text = clean_text(text)

    ingredients = extract_ingredients(text)

    allergens = detect_allergens(text)

    evidence = get_allergen_evidence(text)

    profile = create_profile(
        st.session_state.profile
    )

    personal_risks = check_personal_risk(
        allergens,
        profile
    )

    direct = extract_contains_statements(text)

    precautionary = extract_precautionary_statements(text)

    result = {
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

    # Store all information required for comparison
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
# DISPLAY ANALYSIS RESULTS
# --------------------------------------------------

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
            st.markdown(f"• {ingredient}")

    else:

        st.warning(
            "No ingredients were extracted. "
            "Check the OCR text and ingredient heading."
        )

    st.subheader("⚠️ Allergen Detection")

    if result["allergens"]:

        for allergen in result["allergens"]:

            name = display_name(allergen)

            st.markdown(f"**🔴 {name}**")

            matched = result["evidence"].get(
                allergen,
                []
            )

            if matched:
                st.write(
                    "Matched terms: " + ", ".join(matched)
                )

    else:

        st.success(
            "No matching allergen terms were identified "
            "in the recognized text."
        )

    st.subheader("👤 Personalized Risk Screening")

    if result["personal_risks"]:

        for allergen in result["personal_risks"]:

            st.error(
                f"Personal Profile Match: {display_name(allergen)}"
            )

    else:

        st.info(
            "No detected allergens matched your selected profile."
        )

    st.subheader("🔴 Direct Contains Statements")

    if result["direct"]:

        for statement in result["direct"]:
            st.markdown(f"• {statement}")

    else:
        st.write("No direct contains statement identified.")

    st.subheader("🟠 Precautionary Statements")

    if result["precautionary"]:

        for statement in result["precautionary"]:
            st.markdown(f"• {statement}")

    else:
        st.write("No precautionary statement identified.")

    st.caption(
        "This is a keyword-based screening result, "
        "not a guarantee that a product is allergen-free."
    )


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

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


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if page == "Dashboard":

    st.title("🥗 Smart FoodGuard AI")
    st.markdown("### Intelligent Food Ingredient Analysis & Personalized Allergen Risk Screening")
    st.caption("AI • OCR • NLP • Machine Learning")
    st.markdown("---")

    history = load_history()
    if not isinstance(history, list):
        history = []

    st.subheader("📊 Project Overview")
    col1, col2, col3 = st.columns(3)
    col1.metric("📸 Total Scans", len(history), help="Total saved food-label scans")
    col2.metric("⚠️ Saved Allergens", len(st.session_state.profile), help="Allergens in your personal profile")
    col3.metric("🔍 Scanned Products", len(st.session_state.products), help="Products available for comparison")

    st.markdown("---")
    st.subheader("✨ Welcome to Smart FoodGuard AI")
    st.write(
        "Smart FoodGuard AI helps users understand food labels by extracting ingredient information, "
        "identifying possible allergens, screening against a personal allergen profile and comparing scanned products."
    )

    st.subheader("🚀 Main Features")
    feature_data = [
        ("📸 AI Food Scanner", "Upload or capture food-label images and extract printed text."),
        ("⚠️ Allergen Detection", "Identify possible allergens such as milk, peanuts, soy, wheat and eggs."),
        ("👤 Personal Allergen Profile", "Save selected allergens and check them against scanned products."),
        ("🔍 Product Comparison", "Compare detected allergens, direct declarations and precautionary warnings."),
        ("🤖 ML Statement Classification", "Classify statements as Contains, Precautionary or Other."),
        ("📋 Scan History", "Review and download previously saved scan records.")
    ]
    for start in range(0, len(feature_data), 2):
        cols = st.columns(2)
        for col, (heading, description) in zip(cols, feature_data[start:start + 2]):
            with col:
                with st.container(border=True):
                    st.markdown(f"#### {heading}")
                    st.write(description)

    st.markdown("---")
    st.subheader("📋 Recent Scan Activity")
    if history:
        recent = pd.DataFrame(history).tail(5)
        st.dataframe(recent, use_container_width=True, hide_index=True)
    else:
        st.info("No scans available yet. Visit AI Food Scanner to analyze your first food label.")

    st.markdown("---")
    st.subheader("⚙️ How FoodGuard AI Works")
    steps = [
        "Upload or capture a food-label image.",
        "Extract printed text using OCR.",
        "Clean and process the recognized text.",
        "Identify possible allergens and label statements.",
        "Check results against your personal allergen profile.",
        "Save and compare scanned food products."
    ]
    for number, step in enumerate(steps, start=1):
        st.write(f"**{number}.** {step}")

    st.warning(
        "FoodGuard AI is an informational screening assistant. OCR and keyword matching can miss or incorrectly "
        "identify information. Always verify the original food packaging."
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
                    "Reading and extracting food-label text..."
                ):

                    extracted_text = perform_ocr(image)

                if extracted_text.strip():

                    result = analyze_food_label(
                        extracted_text,
                        product_name.strip() or "Unnamed Product"
                    )

                    save_analysis(result)

                    st.session_state["corrected_ocr_text"] = extracted_text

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

    # OCR TEXT CORRECTION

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
                "Corrected text analyzed and saved successfully!"
            )

            st.rerun()

        else:

            st.warning(
                "Please enter some label text first."
            )

    st.caption(
        "Always verify recognized text against the original packaging."
    )


# --------------------------------------------------
# ALLERGEN PROFILE
# --------------------------------------------------

elif page == "Allergen Profile":

    st.title("👤 Personal Allergen Profile")

    st.write(
        "Select the allergens you want FoodGuard AI "
        "to screen for during product analysis."
    )

    options = list(ALLERGEN_NAMES.keys())

    selected = st.multiselect(
        "Select your allergens",
        options=options,
        default=st.session_state.profile,
        format_func=display_name,
        key="profile_selection"
    )

    if st.button(
        "💾 Save My Profile",
        use_container_width=True
    ):

        st.session_state.profile = selected

        st.success(
            "Your allergen profile has been saved!"
        )

    st.markdown("---")

    st.subheader("Your Saved Profile")

    if st.session_state.profile:

        for allergen in st.session_state.profile:
            st.markdown(f"⚠️ {display_name(allergen)}")

    else:

        st.info(
            "No allergens selected yet."
        )


# --------------------------------------------------
# PRODUCT COMPARISON
# --------------------------------------------------

elif page == "Product Comparison":

    st.title("🔍 Food Product Comparison")

    st.write(
        "Compare two scanned products using detected allergens, "
        "direct contains statements and precautionary warnings."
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

                st.markdown("---")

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

                st.subheader("🔴 Direct Contains Statement Comparison")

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

                st.markdown("---")

                st.subheader("📋 Comparison Summary")

                summary = {
                    "Comparison Category": [
                        "Common Allergens",
                        "Unique Allergens in Product 1",
                        "Unique Allergens in Product 2",
                        "Common Contains Statements",
                        "Common Precautionary Warnings",
                        "Common Personal Risks"
                    ],
                    "Results": [
                        ", ".join(comparison["Common Allergens"]) or "None identified",
                        ", ".join(comparison["Unique to Product 1"]) or "None identified",
                        ", ".join(comparison["Unique to Product 2"]) or "None identified",
                        ", ".join(comparison["Common Contains Statements"]) or "None identified",
                        ", ".join(comparison["Common Precautionary Warnings"]) or "None identified",
                        ", ".join(comparison["Common Personal Risks"]) or "None identified"
                    ]
                }

                st.dataframe(
                    pd.DataFrame(summary),
                    use_container_width=True,
                    hide_index=True
                )

                st.warning(
                    "Comparison results are based on OCR text and "
                    "keyword matching. Fewer detected matches do not "
                    "mean a product is safer. Always verify the original "
                    "packaging and consult the manufacturer when needed."
                )


# --------------------------------------------------
# SCAN HISTORY
# --------------------------------------------------
elif page == "Disease-Based Nutrition":

    st.title("🥗 Disease-Based Nutrition Analysis")

    st.write(
        "Analyze nutrition information from food labels "
        "based on selected health conditions."
    )

    st.info(
        "This feature provides nutrition information only. "
        "It does not diagnose conditions or determine whether "
        "a food is medically safe for you."
    )

    if "health_nutrition_text" not in st.session_state:
        st.session_state.health_nutrition_text = st.session_state.get(
            "ocr_text", ""
        )

    condition = st.selectbox(
        "Select Health Condition",
        [
            "Diabetes",
            "Hypertension",
            "Kidney Disease",
            "Bone Health"
        ]
    )

    nutrition_text = st.text_area(
        "Nutrition Label Text",
        key="health_nutrition_text",
        height=200,
        placeholder="Paste nutrition information here..."
    )

    
    if st.button("🔍 Analyze Nutrition", use_container_width=True):

        if not nutrition_text.strip():
            st.warning("Please enter nutrition label information.")

        else:
            nutrition = extract_nutrition(nutrition_text)

            if not nutrition:
                st.error(
                    "No nutrition values detected. "
                    "Check the label text and try again."
                )

            else:
                st.success("Nutrition information extracted!")

                st.subheader("📊 Original Nutrition Values")

                for nutrient, details in nutrition.items():
                    st.metric(
                        nutrient.replace("_", " ").title(),
                        f"{details['value']:g} {details['unit']}"
                    )

                st.divider()

                st.subheader("🍽️ Serving Size Calculator")

                serving_size = st.number_input(
                    "Label serving size (grams)",
                    min_value=1.0,
                    value=100.0,
                    step=1.0
                )

                eating_size = st.number_input(
                    "Your planned quantity (grams)",
                    min_value=1.0,
                    value=50.0,
                    step=1.0
                )

                multiplier = eating_size / serving_size

                scaled_nutrition = calculate_serving_values(
                    nutrition,
                    multiplier
                )

                st.write(
                    f"Calculated values for **{eating_size:g} g**"
                )

                for nutrient, details in scaled_nutrition.items():
                    st.metric(
                        nutrient.replace("_", " ").title(),
                        f"{details['value']:g} {details['unit']}"
                    )

                st.divider()

                result = analyze_health_conditions(
                    nutrition,
                    condition
                )

                st.subheader("🧬 Personalized Nutrition Insights")

                st.info(result["description"])

                for nutrient, details in result["nutrients"].items():

                    name = nutrient.replace("_", " ").title()

                    if details["value"] is None:
                        st.warning(f"{name}: Not found on label.")

                    else:
                        st.write(
                            f"**{name}:** "
                            f"{details['value']} {details['unit']}"
                        )

                        st.caption(details["original_text"])

                st.warning(
                    "These calculations assume the label values are "
                    "accurate and refer to the stated serving size. "
                    "Verify the original package. This is not medical advice."
                )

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
# ML MODEL TRAINING
# --------------------------------------------------

elif page == "ML Model Training":

    st.title("🤖 Food Label ML Classification")
    st.markdown("Classify food-label statements into **CONTAINS**, **PRECAUTIONARY** and **OTHER** categories.")

    st.info("This text-classification model supports statement categorization. Allergen-name detection is handled separately by the allergen detector.")

    st.subheader("🚀 Train and Evaluate the Model")
    if st.button("🚀 Train ML Model", use_container_width=True):
        with st.spinner("Training the machine learning model..."):
            try:
                results = train_classifier()
                st.session_state["foodguard_model"] = results["model"]
                st.session_state["foodguard_training_results"] = results
                st.success("Model training completed!")
            except Exception as error:
                st.error(f"Training error: {error}")

    results = st.session_state.get("foodguard_training_results")
    if results:
        st.markdown("---")
        st.subheader("📈 Model Performance")
        st.metric("Test Accuracy", f"{results['accuracy'] * 100:.2f}%")
        st.caption("Evaluation on the held-out test split. A small illustrative dataset can produce an optimistic score; this is not a guarantee of real-world accuracy.")

        report_df = pd.DataFrame(results["report"]).transpose()
        display_metrics = report_df.loc[report_df.index.intersection(results["classes"]), ["precision", "recall", "f1-score"]]
        col1, col2 = st.columns([1, 1])
        with col1:
            st.markdown("#### Classification Metrics")
            st.dataframe(report_df, use_container_width=True)
        with col2:
            st.markdown("#### Class-wise F1 Score")
            if not display_metrics.empty:
                st.bar_chart(display_metrics[["f1-score"]])

        st.markdown("#### Confusion Matrix")
        matrix_df = pd.DataFrame(results["confusion_matrix"], index=results["classes"], columns=results["classes"])
        st.dataframe(matrix_df, use_container_width=True)

    st.markdown("---")
    st.subheader("🧪 Test a Food Label Statement")
    test_text = st.text_area(
        "Enter a food-label statement",
        placeholder="Example: May contain traces of peanuts",
        key="ml_test_statement"
    )
    if st.button("🔍 Predict Statement", use_container_width=True):
        if test_text.strip():
            model = st.session_state.get("foodguard_model")
            if model is None:
                model = load_classifier()
            if model is None:
                st.warning("Please train the model first or make sure a trained model file is available.")
            else:
                try:
                    prediction = predict_statement(test_text, model)
                    label = prediction["label"]
                    confidence = float(prediction["confidence"])
                    explanations = {
                        "CONTAINS": "The statement appears to directly declare an ingredient or allergen.",
                        "PRECAUTIONARY": "The statement appears to describe a possible trace or cross-contact warning.",
                        "OTHER": "The statement does not appear to match the two allergen-label statement categories."
                    }
                    st.success(f"Predicted Category: {label}")
                    st.metric("Model Confidence Estimate", f"{confidence:.2f}%")
                    st.progress(max(0.0, min(confidence / 100.0, 1.0)))
                    st.info(explanations.get(label, "The model returned a category."))
                    st.caption("Confidence is a model estimate, not a probability that the label is correct. Verify the original packaging.")
                except Exception as error:
                    st.error(f"Prediction error: {error}")
        else:
            st.warning("Enter a statement first.")

elif page == "About Project":

    st.title("ℹ️ About Smart FoodGuard AI")

    st.write(
        "Smart FoodGuard AI is an intelligent food label "
        "analysis system designed to help users understand "
        "ingredient lists and identify possible allergens."
    )

    st.subheader("🚀 Technologies Used")

    technologies = [
        "Python",
        "Streamlit",
        "EasyOCR",
        "OpenCV",
        "Pandas",
        "NumPy",
        "JSON"
    ]

    for technology in technologies:
        st.markdown(f"• {technology}")

    st.subheader("⚙️ Main Modules")

    modules = {
        "OCR Engine": "Extracts text from food label images.",
        "Image Preprocessing": "Improves image quality before OCR.",
        "Text Cleaning": "Normalizes recognized label text.",
        "Allergen Detector": "Matches possible allergen terms.",
        "Personal Profile": "Checks detected allergens against selected profiles.",
        "Product Comparison": "Compares allergens, declarations, warnings and personal risks.",
        "Scan History": "Stores previous scan results."
    }

    for name, description in modules.items():

        with st.expander(name):
            st.write(description)

    st.markdown("---")

    st.subheader("📌 Project Disclaimer")

    st.warning(
        "This application is an informational screening assistant "
        "and is not a medical or food-safety certification system. "
        "OCR can misread text, and allergen matching may produce "
        "false positives or false negatives. Always verify the "
        "complete original packaging and contact the manufacturer "
        "when allergen information is unclear."
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")

st.markdown(
    """
    <div class="footer">
        🥗 <b>Smart FoodGuard AI</b><br>
        Intelligent Food Ingredient Analysis and
        Personalized Allergen Risk Screening<br>
        AI & ML Mini Project
    </div>
    """,
    unsafe_allow_html=True
)
