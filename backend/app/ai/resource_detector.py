RESOURCE_KEYWORDS = {
    "finance": {
        "revenue",
        "profit",
        "expense",
        "expenses",
        "financial",
        "finance",
        "sales revenue",
    },

    "hr": {
        "employee",
        "employees",
        "leave",
        "attendance",
        "hr",
        "human resources",
    },

    "sales": {
        "sales",
        "customer",
        "customers",
        "order",
        "orders",
    },

    "operations": {
        "production",
        "operations",
        "inventory",
        "stock",
        "shipment",
    },

    "reports": {
        "report",
        "reports",
        "summary",
        "performance",
    },
}


def detect_resource(text):
    text = text.lower()

    for resource, keywords in RESOURCE_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text:
                return resource

    return None