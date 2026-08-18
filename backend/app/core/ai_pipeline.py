from app.ai.assistant import VoiceAssistant
from app.ai.resource_detector import detect_resource
from app.database.repositories import check_employee_permission


class AIPipeline:

    def __init__(self):
        self.assistant = VoiceAssistant()

    def process(self, employee_id, user_text, company_data):

        # 1. Detect requested company resource
        resource = detect_resource(user_text)

        if not resource:
            return {
                "success": False,
                "authorized": False,
                "reason": "Could not determine requested resource",
                "question": user_text,
            }

        # 2. Check V3 RBAC
        authorization = check_employee_permission(
            employee_id,
            resource,
        )

        if not authorization["authorized"]:
            return {
                "success": False,
                "authorized": False,
                "reason": authorization["reason"],
                "employee_id": employee_id,
                "resource": resource,
                "question": user_text,
            }

        # 3. Only after authorization, get company data
        resource_data = company_data.get(resource)

        # 4. Send ONLY authorized data to LLM
        answer = self.assistant.answer(
            user_text,
            resource_data,
        )

        return {
            "success": True,
            "authorized": True,
            "employee_id": employee_id,
            "resource": resource,
            "question": user_text,
            "response": answer,
        }