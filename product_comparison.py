
def compare_products(product1, product2):
    """Compare two scanned food products."""

    def get_list(product, key):
        value = product.get(key, [])

        if isinstance(value, str):
            value = [value]

        return sorted(set(
            str(item).strip().lower()
            for item in value
            if str(item).strip()
        ))

    # Detected allergens
    allergens1 = set(get_list(product1, "allergens"))
    allergens2 = set(get_list(product2, "allergens"))

    # Direct contains declarations
    contains1 = set(get_list(product1, "contains"))
    contains2 = set(get_list(product2, "contains"))

    # Precautionary warnings
    warnings1 = set(get_list(product1, "warnings"))
    warnings2 = set(get_list(product2, "warnings"))

    # Personalized risks
    risks1 = set(get_list(product1, "personal_risks"))
    risks2 = set(get_list(product2, "personal_risks"))

    comparison = {
        "Product 1": product1.get("product_name", "Product 1"),
        "Product 2": product2.get("product_name", "Product 2"),

        "Common Allergens": sorted(allergens1 & allergens2),

        "Unique to Product 1": sorted(allergens1 - allergens2),

        "Unique to Product 2": sorted(allergens2 - allergens1),

        "Common Contains Statements": sorted(contains1 & contains2),

        "Contains Statements Only in Product 1": sorted(
            contains1 - contains2
        ),

        "Contains Statements Only in Product 2": sorted(
            contains2 - contains1
        ),

        "Common Precautionary Warnings": sorted(
            warnings1 & warnings2
        ),

        "Warnings Only in Product 1": sorted(
            warnings1 - warnings2
        ),

        "Warnings Only in Product 2": sorted(
            warnings2 - warnings1
        ),

        "Common Personal Risks": sorted(risks1 & risks2),

        "Personal Risks Only in Product 1": sorted(
            risks1 - risks2
        ),

        "Personal Risks Only in Product 2": sorted(
            risks2 - risks1
        )
    }

    return comparison
