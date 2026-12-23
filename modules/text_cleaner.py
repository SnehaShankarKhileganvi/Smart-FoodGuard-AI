
import re


def clean_text(text):
    """Clean and normalize OCR text."""

    text = str(text).lower()
    text = text.replace("\n", " ")
    text = text.replace("|", " ")

    text = re.sub(r"[^a-z0-9,\s():%./-]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def extract_ingredients(text):
    """Extract ingredients from recognized food-label text."""

    text = clean_text(text)

    patterns = [
        r"\bingredients?\b\s*[:\-]?",
        r"\bingredlents?\b\s*[:\-]?",
        r"\bingredients?\s+are\b",
        r"\bingredients?\s+include\b",
        r"\bingredients?\s+list\b",
        r"\bingredient\s+composition\b",
        r"\bcomposition\b\s*[:\-]?"
    ]

    start = -1

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            start = match.end()
            break

    if start == -1:
        return []

    ingredient_text = text[start:]

    stop_patterns = [
        r"\ballergen information\b",
        r"\ballergy information\b",
        r"\bcontains?\b",
        r"\bmay contain\b",
        r"\bmight contain\b",
        r"\bmanufactured by\b",
        r"\bmanufactured at\b",
        r"\bmarketed by\b",
        r"\bnutritional information\b",
        r"\bnutrition information\b",
        r"\bserving size\b",
        r"\bbest before\b",
        r"\bexpiry date\b",
        r"\bfssai\b",
        r"\bcustomer care\b",
        r"\bnet wt\b",
        r"\bnet weight\b",
        r"\bstorage instructions\b",
        r"\bstore in\b",
        r"\bpacked by\b",
        r"\bmanufactured in\b"
    ]

    positions = []

    for pattern in stop_patterns:
        match = re.search(pattern, ingredient_text)

        if match:
            positions.append(match.start())

    if positions:
        ingredient_text = ingredient_text[:min(positions)]

    ingredients = re.split(r"[,;]", ingredient_text)

    cleaned = []

    for item in ingredients:

        item = item.strip(" :.-")

        if len(item) < 2:
            continue

        if re.fullmatch(r"[\d\s.%/-]+", item):
            continue

        cleaned.append(item)

    return list(dict.fromkeys(cleaned))


def extract_contains_statements(text):
    """Extract direct contains declarations."""

    text = clean_text(text)

    pattern = (
        r"(?<!may )(?<!might )\bcontains?\b\s*[:\-]?\s*"
        r"(.*?)(?=\b(?:may contain|might contain|"
        r"store in|storage|net wt|net weight|best before|"
        r"manufactured by|marketed by|fssai)\b|[.;]|$)"
    )

    matches = re.findall(pattern, text)

    statements = []

    for match in matches:

        statement = match.strip(" :,-.")

        statement = re.sub(
            r"\bcontain\b",
            "",
            statement
        )

        statement = re.sub(
            r"\s+",
            " ",
            statement
        ).strip(" ,:-.")

        if statement:
            statements.append("contains " + statement)

    return list(dict.fromkeys(statements))


def extract_precautionary_statements(text):
    """Extract precautionary allergen warnings."""

    text = clean_text(text)

    patterns = [
        r"\bmay contain\b[^.;]*",
        r"\bmight contain\b[^.;]*",
        r"\btraces of\b[^.;]*",
        r"\bprocessed in a facility\b[^.;]*",
        r"\bmanufactured in a facility\b[^.;]*",
        r"\bmade in a facility\b[^.;]*",
        r"\bshared equipment\b[^.;]*"
    ]

    statements = []

    for pattern in patterns:

        matches = re.findall(pattern, text)

        for match in matches:

            statement = match.strip(" .,:-")

            if statement:
                statements.append(statement)

    return list(dict.fromkeys(statements))
