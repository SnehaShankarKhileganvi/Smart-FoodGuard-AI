
import easyocr
import numpy as np
import cv2
import streamlit as st


@st.cache_resource
def load_reader():
    return easyocr.Reader(['en'], gpu=False)


def prepare_image(image):
    image = np.array(image)

    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    else:
        gray = image.copy()

    height, width = gray.shape

    # Resize small images for better text recognition
    if width < 1800:
        scale = 1800 / width
        gray = cv2.resize(
            gray,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_CUBIC
        )

    # Improve contrast
    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(gray)

    # Reduce noise
    denoised = cv2.bilateralFilter(
        enhanced,
        5,
        50,
        50
    )

    return denoised


def extract_text(image):

    reader = load_reader()

    processed = prepare_image(image)

    results = reader.readtext(
        processed,
        detail=1,
        paragraph=False,
        batch_size=1
    )

    lines = []

    for result in results:
        detected_text = result[1]
        confidence = result[2]

        if confidence >= 0.15:
            lines.append(detected_text)

    return " ".join(lines).strip()
