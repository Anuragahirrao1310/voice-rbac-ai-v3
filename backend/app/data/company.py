"""
V3 Controlled Company Data
==========================

NovaTech Industries Pvt. Ltd.

This file contains the controlled company information
available to the V3 Voice RBAC AI system.

IMPORTANT:
    This is demo/company data.

    The AI is only allowed to answer using the resource
    that has already passed the RBAC permission check.
"""


COMPANY_DATA = {

    # =========================================================
    # COMPANY
    # =========================================================

    "company": {

        "company_name": "NovaTech Industries Pvt. Ltd.",

        "industry": "Technology and Industrial Solutions",

        "headquarters": "Pune, Maharashtra, India",

        "financial_year": "FY2026",

        "current_quarter": "Q3 FY2026",

        "business_status": "Stable growth",

    },


    # =========================================================
    # FINANCE
    # =========================================================

    "finance": {

        "financial_year": "FY2026",

        "current_quarter": "Q3 FY2026",

        "revenue_current_quarter": "₹14.8 crore",

        "revenue_previous_quarter": "₹13.1 crore",

        "annual_revenue": "₹48.6 crore",

        "net_profit_current_quarter": "₹2.4 crore",

        "annual_net_profit": "₹7.4 crore",

        "operating_expenses": "₹9.7 crore",

        "annual_operating_expenses": "₹31.8 crore",

        "profit_margin": "16.2%",

        "annual_profit_margin": "15.2%",

        "cash_balance": "₹12.6 crore",

        "annual_budget": "₹52 crore",

        "budget_utilized": "₹38.4 crore",

        "budget_remaining": "₹13.6 crore",

        "revenue_growth": "12.8%",

        "profit_growth": "14.3%",

        "financial_status": "Healthy",

        "major_financial_risk": "Increasing operating costs",
        "gross_profit": "₹5.8 crore",
        "gross_margin": "39.2%",
        "ebitda": "₹3.5 crore",
        "accounts_receivable": "₹4.2 crore",
        "accounts_payable": "₹2.7 crore",
        "debt": "₹3.1 crore",
        "tax_paid_current_quarter": "₹0.72 crore",
        "operating_cash_flow": "₹2.9 crore",
        "capital_expenditure": "₹1.4 crore",
        "cost_growth": "8.1%",

    },


    # =========================================================
    # HR
    # =========================================================

    "hr": {

        "total_employees": 248,

        "active_employees": 241,

        "employees_on_leave": 7,

        "new_hires_this_quarter": 18,

        "employees_left_this_quarter": 5,

        "attrition_rate": "6.2%",

        "open_positions": 14,

        "monthly_payroll": "₹1.86 crore",

        "annual_payroll": "₹22.3 crore",

        "departments": 8,

        "working_days": "Monday to Friday",

        "average_attendance": "94.6%",

        "employee_satisfaction": "87%",

        "training_hours_per_employee": 18,

        "hr_status": "Healthy",
        "full_time_employees": 219,
        "contract_employees": 22,
        "remote_employees": 46,
        "departments_with_open_positions": 5,
        "average_tenure_years": 3.4,
        "training_completion_rate": "89%",
        "critical_open_positions": 4,
        "employee_turnover_trend": "Stable",

    },


    # =========================================================
    # SALES
    # =========================================================

    "sales": {

        "total_customers": 1842,

        "new_customers_this_quarter": 126,

        "repeat_customers": 1374,

        "quarterly_sales": "₹14.8 crore",

        "monthly_sales": "₹5.1 crore",
        "qualified_leads": 218,
        "new_leads_this_quarter": 436,
        "sales_pipeline_weighted": "₹5.9 crore",
        "average_sales_cycle_days": 42,
        "win_rate": "31.4%",
        "sales_target_gap": "₹0.7 crore",
        "largest_customer_segment": "Enterprise",
        "top_product_category": "Industrial Automation",

        "sales_growth": "9.4%",

        "sales_target_current_quarter": "₹15.5 crore",

        "sales_target_achievement": "95.5%",

        "conversion_rate": "18.7%",

        "active_deals": 73,

        "closed_deals_this_quarter": 41,

        "lost_deals_this_quarter": 12,

        "sales_pipeline_value": "₹8.6 crore",

        "average_order_value": "₹2.4 lakh",

        "customer_retention_rate": "92.1%",

        "top_region": "West India",

        "second_best_region": "South India",

        "customer_satisfaction": "91%",

        "sales_status": "Near target",

    },


    # =========================================================
    # PROJECTS
    # =========================================================

    "projects": {

        "total_active_projects": 3,

        "total_completed_projects_this_year": 7,

        "projects_on_track": 2,

        "projects_delayed": 1,
        

        "projects": [

            {
                "name": "Project Atlas",

                "manager": "Rahul Mehta",

                "department": "Product Engineering",

                "status": "On Track",

                "completion": "72%",

                "deadline": "2026-10-15",

                "budget": "₹3.2 crore",

                "budget_used": "₹2.1 crore",

                "risk": "Low",

                "next_milestone": "System Integration",

            },

            {
                "name": "Project Orion",

                "manager": "Priya Sharma",

                "department": "Enterprise Solutions",

                "status": "Delayed",

                "completion": "54%",

                "deadline": "2026-09-30",

                "budget": "₹2.4 crore",

                "budget_used": "₹1.8 crore",

                "risk": "Medium",

                "next_milestone": "Client Acceptance Testing",

            },

            {
                "name": "Project Phoenix",

                "manager": "Amit Joshi",

                "department": "Research and Development",

                "status": "On Track",

                "completion": "38%",

                "deadline": "2026-12-20",

                "budget": "₹4.1 crore",

                "budget_used": "₹1.5 crore",

                "risk": "Low",

                "next_milestone": "Prototype Validation",

            },

        ],

        "overall_project_status": "Mostly on track",

        "major_project_risk": "Project Orion delay",
        "total_project_budget": "₹9.7 crore",
        "total_budget_used": "₹5.4 crore",
        "budget_utilization": "55.7%",
        "average_completion": "54.7%",

    },


    # =========================================================
    # OPERATIONS
    # =========================================================

    "operations": {

        "inventory_units": 28450,

        "inventory_value": "₹6.8 crore",

        "production_today": 8420,

        "daily_production_capacity": 10000,

        "production_target_today": 9000,

        "production_efficiency": "93.5%",

        "production_status": "On track",

        "pending_shipments": 37,

        "delayed_shipments": 5,

        "on_time_delivery_rate": "94.3%",

        "active_suppliers": 84,

        "critical_suppliers": 6,

        "warehouse_utilization": "78%",

        "raw_material_availability": "92%",

        "equipment_uptime": "96.1%",

        "maintenance_tasks_pending": 4,

        "operations_status": "Stable",

        "major_operations_risk": "Five delayed shipments",
        "production_yesterday": 8170,
        "production_last_week_average": 8290,
        "inventory_target": 30000,
        "inventory_reorder_level": 18000,
        "inventory_days_of_cover": 26,
        "average_daily_shipments": 42,
        "shipment_backlog": 12,
        "supplier_on_time_rate": "91.8%",
        "production_defect_rate": "1.7%",

    },
    # =========================================================
    # executive
    # =========================================================
    "executive": {
    "business_health": {
        "overall_status": "Stable growth",
        "overall_health": "Healthy",
        "performance": "Above target",
        "growth": "Positive"
    },

    "key_kpis": {
        "revenue": "₹14.8 crore",
        "profit": "₹2.4 crore",
        "profit_margin": "16.2%",
        "revenue_growth": "12.8%",
        "active_employees": 241,
        "total_customers": 1842,
        "new_customers": 126,
        "sales_target_achievement": "95.5%",
        "active_projects": 3,
        "delayed_projects": 1,
        "production_today": 8420,
        "inventory_units": 28450,
        "customer_satisfaction": "91%"
    },
    "decision_metrics": {
    "revenue_vs_previous_quarter": "13% increase",
    "profit_vs_previous_quarter": "14.3% increase",
    "sales_target_gap": "₹0.7 crore",
    "project_delay_count": 1,
    "delayed_shipments": 5,
    "employee_attrition": "6.2%",
    "cash_balance": "₹12.6 crore",
    },

    

    "financial_health": {
        "status": "Healthy",
        "revenue": "₹14.8 crore",
        "profit": "₹2.4 crore",
        "profit_margin": "16.2%",
        "cash_balance": "₹12.6 crore",
        "budget_remaining": "₹13.6 crore",
        "major_risk": "Increasing operating costs"
    },

    "sales_health": {
        "status": "Near target",
        "sales": "₹14.8 crore",
        "target": "₹15.5 crore",
        "achievement": "95.5%",
        "new_customers": 126,
        "pipeline": "₹8.6 crore",
        "customer_retention": "92.1%"
    },

    "people_health": {
        "status": "Healthy",
        "active_employees": 241,
        "new_hires": 18,
        "attrition": "6.2%",
        "attendance": "94.6%",
        "employee_satisfaction": "87%"
    },

    "project_health": {
        "status": "Mostly on track",
        "active_projects": 3,
        "on_track": 2,
        "delayed": 1,
        "major_risk": "Project Orion delay"
    },

    "operations_health": {
        "status": "Stable",
        "production_today": 8420,
        "production_efficiency": "93.5%",
        "inventory": 28450,
        "delayed_shipments": 5,
        "on_time_delivery": "94.3%"
    },

    "targets": {
        "sales": {
            "target": "₹15.5 crore",
            "actual": "₹14.8 crore",
            "achievement": "95.5%",
            "status": "Near target"
        }
    },

    "trends": {
        "revenue": {
            "current": "₹14.8 crore",
            "previous": "₹13.1 crore",
            "change": "13%",
            "direction": "up"
        }
    },

    "major_risks": [
        {
            "area": "Projects",
            "risk": "Project Orion delay",
            "severity": "Medium"
        },
        {
            "area": "Finance",
            "risk": "Increasing operating costs",
            "severity": "Medium"
        },
        {
            "area": "Operations",
            "risk": "Five delayed shipments",
            "severity": "Medium"
        }
    ],

    "opportunities": [
        "Strong customer growth in West India",
        "Sales pipeline worth ₹8.6 crore",
        "Available production capacity"
    ],
    "management_priorities": [
    "Resolve Project Orion delay",
    "Reduce increasing operating costs",
    "Close the ₹0.7 crore sales target gap",
    "Reduce delayed shipments",
    ],
    "opportunities": [
    {
        "area": "Sales",
        "opportunity": "Strong West India customer growth",
        "impact": "High",
    },
    {
        "area": "Sales",
        "opportunity": "₹8.6 crore active sales pipeline",
        "impact": "High",
    },
    {
        "area": "Operations",
        "opportunity": "1,580 units of unused daily production capacity",
        "impact": "Medium",
    },
    ],

    "executive_summary": {
        "business": "Stable growth",
        "financial": "Healthy",
        "sales": "Near target",
        "people": "Healthy",
        "projects": "Mostly on track",
        "operations": "Stable",
        "major_risk": "Project Orion delay"
    }
    
},



    # =========================================================
    # REPORTS
    # =========================================================

    "reports": {

        "latest_report_period": "Q3 FY2026",

        "monthly_performance": "Above target",

        "overall_status": "Healthy",

        "quarterly_report": {

            "period": "Q3 FY2026",

            "revenue": "₹14.8 crore",

            "net_profit": "₹2.4 crore",

            "profit_margin": "16.2%",

            "employee_count": 248,

            "new_customers": 126,

            "customer_satisfaction": "91%",

            "sales_growth": "9.4%",

            "active_projects": 3,

            "projects_delayed": 1,

            "production_today": 8420,

            "inventory_units": 28450,

        },

        "annual_report": {

            "period": "FY2026",

            "revenue": "₹48.6 crore",

            "net_profit": "₹7.4 crore",

            "profit_margin": "15.2%",

            "revenue_growth": "12.8%",

            "total_employees": 248,

            "total_customers": 1842,

            "completed_projects": 7,

        },

        "management_report": {

            "business_status": "Stable growth",

            "financial_status": "Healthy",

            "hr_status": "Healthy",

            "sales_status": "Near target",

            "project_status": "Mostly on track",

            "operations_status": "Stable",

            "major_risk": "Project Orion delay",

            "customer_satisfaction": "91%",

        },

        "monthly_report": {

            "monthly_sales": "₹5.1 crore",

            "production_today": 8420,

            "production_efficiency": "93.5%",

            "customer_satisfaction": "91%",

            "employee_attendance": "94.6%",

            "overall_status": "Above target",

        },

    },

}


# =========================================================
# COMPANY DATA ACCESS
# =========================================================

class CompanyData:

    def get(self, resource):

        if not resource:
            return "No information is available for this resource."

        resource = resource.lower().strip()

        data = COMPANY_DATA.get(resource)

        if data is None:
            return "No information is available for this resource."

        return data