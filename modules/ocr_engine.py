
import pytesseract
import numpy as np
import cv2


def prepare_image(image):
    image = np.array(image)

    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    else:
        gray = image.copy()

    height, width = gray.shape

    if width < 1800:
        scale = 1800 / width
        gray = cv2.resize(
            gray,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_CUBIC
        )

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(gray)

    denoised = cv2.bilateralFilter(
        enhanced,
        5,
        50,
        50
    )

    return denoised


def extract_text(image):
    processed = prepare_image(image)

    config = "--oem 3 --psm 6"

    text = pytesseract.image_to_string(
        processed,
        lang="eng",
        config=config
    )

    return " ".join(text.split()).strip()
