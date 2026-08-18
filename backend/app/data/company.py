COMPANY_DATA = {
    "finance": {
        "revenue": "₹12.5 crore",
        "quarter": "Q2 FY2026",
        "profit": "₹2.1 crore",
        "expenses": "₹10.4 crore",
    },

    "sales": {
        "monthly_sales": "₹3.8 crore",
        "orders_today": 184,
        "top_region": "West India",
    },

    "operations": {
        "production_today": "8,420 units",
        "production_target": "9,000 units",
        "efficiency": "93.5%",
        "status": "On track",
    },

    "hr": {
        "total_employees": 248,
        "open_positions": 12,
        "working_days": "Monday to Friday",
    },

    "reports": {
        "monthly_performance": "Above target",
        "customer_satisfaction": "91%",
        "overall_status": "Healthy",
    },
}


class CompanyData:

    def get(self, resource):
        resource = resource.lower()

        data = COMPANY_DATA.get(resource)

        if data is None:
            return "No information is available for this resource."

        return data