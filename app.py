
import streamlit as st
import pandas as pd
import uuid
from datetime import datetime
from PIL import Image
from modules.nutrition_analyzer import (
    extract_nutrition,
    analyze_health_conditions
)
# OCR module will be loaded only when required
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
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #d9eee2;
    box-shadow: 0 3px 12px rgba(0,0,0,0.05);
}

div.stButton > button {
    background: linear-gradient(90deg, #079669, #087f8c);
    color: white;
    border-radius: 10px;
    border: none;
    font-weight: 600;
    padding: 10px 20px;
}

div.stButton > button:hover {
    background: #056b50;
    color: white;
}

.result-card {
    background: white;
    padding: 18px;
    border-radius: 14px;
    border: 1px solid #d8eee1;
    margin-bottom: 12px;
}

.footer {
    text-align: center;
    color: #557366;
    padding: 20px;
    font-size: 13px;
}

.section-heading {
    color: #087f5b;
    font-weight: 700;
}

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
    """Display a list of allergen or warning terms."""

    if items:
        for item in items:
            st.write("• " + display_name(item))
    else:
        st.write("No matching information identified.")


# --------------------------------------------------
# IMAGE OCR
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

    # Run the advanced hybrid analysis
    analysis = analyze_label(
        text,
        st.session_state.profile
    )

    # Keep the old evidence format for compatibility
    evidence = {
        allergen: details["matched_terms"]
        for allergen, details in analysis["evidence"].items()
    }

    result = {
        "id": str(uuid.uuid4())[:8],
        "product": product_name,
        "ingredients": analysis["ingredients"],
        "allergens": analysis["allergens"],
        "evidence": evidence,
        "hybrid_evidence": analysis["evidence"],
        "personal_risks": analysis["personal_risks"],
        "screening": analysis["screening"],
        "direct": analysis["direct"],
        "precautionary": analysis["precautionary"],
        "ocr_text": text,
        "cleaned_text": cleaned_text,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M")
    }

    return result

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

    allergen_names = {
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

    st.subheader("🧠 Recognized Label Text")
    st.text_area(
        "OCR extracted text",
        value=result.get("ocr_text", ""),
        height=150,
        disabled=True
    )

    st.subheader("🥗 Extracted Ingredients")
    ingredients = result.get("ingredients", [])

    if ingredients:
        st.write(", ".join(ingredients))
    else:
        st.warning("No ingredients could be extracted. Please check the OCR text.")

    st.subheader("⚠️ Allergen Detection")
    allergens = result.get("allergens", [])

    if allergens:
        for allergen in allergens:
            name = allergen_names.get(allergen, allergen.replace("_", " ").title())
            st.warning(f"Detected: {name}")

            hybrid_evidence = result.get("hybrid_evidence", {})
            details = hybrid_evidence.get(allergen, {})

            old_evidence = result.get("evidence", {})
            matched_terms = details.get(
                "matched_terms",
                old_evidence.get(allergen, [])
            )

            if matched_terms:
                st.write("**Matched terms:**", ", ".join(matched_terms))

            methods = details.get("methods", [])
            if methods:
                st.caption("Detection method: " + ", ".join(methods))

            if details.get("direct_contains"):
                st.info("This allergen appears in a direct Contains declaration.")

            if details.get("precautionary_warning"):
                st.info("This allergen appears in a precautionary warning.")

    else:
        st.success("No matching allergens were detected in the scanned text.")

    st.subheader("👤 Personalized Risk Screening")
    personal_risks = result.get("personal_risks", [])
    screening = result.get("screening", {})

    if personal_risks:
        for allergen in personal_risks:
            name = allergen_names.get(allergen, allergen.replace("_", " ").title())
            details = screening.get(allergen, {})

            st.error(f"Your allergen profile matches: {name}")

            if details:
                st.write("**Screening result:**", details.get("level", "Detected match"))
                st.write("**Reason:**", details.get("reason", "A matching allergen was detected."))
    else:
        st.success("No matches were found for your selected allergen profile.")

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

    st.info(
        "This application provides informational food-label screening. "
        "OCR and keyword matching may miss ingredients or produce incorrect matches. "
        "Always verify the original packaging and consult a qualified professional "
        "about allergy-related decisions."
    )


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
        "Scan History",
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

    st.markdown(
        "<div class='main-title'>🥗 Smart FoodGuard AI</div>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<div class='sub-title'>"
        "Intelligent Food Ingredient Analysis and "
        "Personalized Allergen Risk Screening"
        "</div>",
        unsafe_allow_html=True
    )

    history = load_history()

    if not isinstance(history, list):
        history = []

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "📸 Total Scans",
        len(history)
    )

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
        "Smart FoodGuard AI is a food label analysis "
        "application that uses Optical Character Recognition "
        "and keyword-based allergen matching."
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
            "Identify possible allergens such as milk, "
            "peanuts, soy, wheat and eggs."
        )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 👤 Personal Profile")
        st.write(
            "Select allergens to screen against "
            "during product analysis."
        )

    with col2:
        st.markdown("### 🔍 Product Comparison")
        st.write(
            "Compare detected allergens, direct declarations "
            "and precautionary warnings between products."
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

    st.warning(
        "FoodGuard AI is an informational screening assistant. "
        "OCR errors and incomplete labels can cause missed "
        "or incorrect allergen matches."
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
                    "Reading food label using EasyOCR..."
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
