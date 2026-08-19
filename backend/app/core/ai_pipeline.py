import time

from app.ai.assistant import VoiceAssistant
from app.ai.resource_detector import detect_resource

from app.database.repositories import (
    check_employee_permission,
    log_audit_event,
)


class AIPipeline:

    def __init__(self):
        self.assistant = VoiceAssistant()

    def process(self, employee_id, user_text, company_data):

        # =====================================================
        # TOTAL AI PIPELINE TIMER
        # =====================================================

        total_start = time.perf_counter()

        print("")
        print("=" * 60)
        print("AI PIPELINE")
        print("=" * 60)

        # =====================================================
        # 1. RESOURCE DETECTION
        # =====================================================

        resource_start = time.perf_counter()

        resource_result = detect_resource(
            user_text
        )

        resource_time = (
            time.perf_counter() - resource_start
        )

        print(
            f"[PERF] Resource detection: "
            f"{resource_time:.2f}s"
        )

        resource = resource_result.get(
            "resource"
        )

        # =====================================================
        # 1A. RESOURCE COULD NOT BE DETERMINED
        # =====================================================

        if not resource:

            reason = resource_result.get(
                "reason",
                "Could not determine requested resource",
            )

            log_audit_event(
                employee_id=employee_id,
                event="RESOURCE_NOT_DETECTED",
                details=(
                    f"question={user_text}; "
                    f"reason={reason}"
                ),
            )

            total_time = (
                time.perf_counter() - total_start
            )

            print(
                f"[PERF] AI TOTAL: "
                f"{total_time:.2f}s"
            )
            print("=" * 60)

            return {
                "success": False,
                "authorized": False,
                "reason": reason,
                "question": user_text,
                "resource": None,
                "confidence": resource_result.get(
                    "confidence",
                    "unknown",
                ),
            }

        # =====================================================
        # 2. RBAC PERMISSION CHECK
        # =====================================================

        rbac_start = time.perf_counter()

        authorization = check_employee_permission(
            employee_id,
            resource,
        )

        rbac_time = (
            time.perf_counter() - rbac_start
        )

        print(
            f"[PERF] RBAC permission: "
            f"{rbac_time:.2f}s"
        )

        # =====================================================
        # 3. PERMISSION DENIED
        # =====================================================

        if not authorization["authorized"]:

            reason = authorization["reason"]

            log_audit_event(
                employee_id=employee_id,
                event="PERMISSION_DENIED",
                details=(
                    f"resource={resource}; "
                    f"question={user_text}; "
                    f"reason={reason}"
                ),
            )

            total_time = (
                time.perf_counter() - total_start
            )

            print(
                f"[PERF] AI TOTAL: "
                f"{total_time:.2f}s"
            )
            print("=" * 60)

            return {
                "success": False,
                "authorized": False,
                "reason": reason,
                "employee_id": employee_id,
                "resource": resource,
                "question": user_text,
            }

        # =====================================================
        # 4. AUTHORIZED RESOURCE
        # =====================================================

        log_audit_event(
            employee_id=employee_id,
            event="RESOURCE_ACCESS_GRANTED",
            details=(
                f"resource={resource}; "
                f"question={user_text}"
            ),
        )

        # =====================================================
        # 5. GET AUTHORIZED COMPANY DATA
        # =====================================================

        data_start = time.perf_counter()

        resource_data = company_data.get(
            resource
        )

        data_time = (
            time.perf_counter() - data_start
        )

        print(
            f"[PERF] Company data lookup: "
            f"{data_time:.2f}s"
        )

        if resource_data is None:

            log_audit_event(
                employee_id=employee_id,
                event="RESOURCE_DATA_MISSING",
                details=(
                    f"resource={resource}; "
                    f"question={user_text}"
                ),
            )

            total_time = (
                time.perf_counter() - total_start
            )

            print(
                f"[PERF] AI TOTAL: "
                f"{total_time:.2f}s"
            )
            print("=" * 60)

            return {
                "success": False,
                "authorized": True,
                "reason": (
                    "Requested resource data is unavailable"
                ),
                "employee_id": employee_id,
                "resource": resource,
                "question": user_text,
            }

        # =====================================================
        # 6. LLM / AI RESPONSE
        # =====================================================

        llm_start = time.perf_counter()

        try:

            answer = self.assistant.answer(
                user_text,
                resource_data,
            )

        except Exception as exc:

            llm_time = (
                time.perf_counter() - llm_start
            )

            print(
                f"[PERF] LLM / Assistant: "
                f"{llm_time:.2f}s"
            )

            print(
                "AI response error:",
                type(exc).__name__,
            )

            log_audit_event(
                employee_id=employee_id,
                event="AI_RESPONSE_FAILED",
                details=(
                    f"resource={resource}; "
                    f"error={type(exc).__name__}"
                ),
            )

            return {
                "success": False,
                "authorized": True,
                "reason": (
                    "Unable to generate response"
                ),
                "employee_id": employee_id,
                "resource": resource,
                "question": user_text,
            }

        llm_time = (
            time.perf_counter() - llm_start
        )

        print(
            f"[PERF] LLM / Assistant: "
            f"{llm_time:.2f}s"
        )

        # =====================================================
        # 6A. EMPTY LLM RESPONSE
        # =====================================================

        if not answer or not str(answer).strip():

            log_audit_event(
                employee_id=employee_id,
                event="AI_RESPONSE_EMPTY",
                details=(
                    f"resource={resource}; "
                    f"question={user_text}"
                ),
            )

            total_time = (
                time.perf_counter() - total_start
            )

            print(
                f"[PERF] AI TOTAL: "
                f"{total_time:.2f}s"
            )
            print("=" * 60)

            return {
                "success": False,
                "authorized": True,
                "reason": (
                    "Unable to generate response"
                ),
                "employee_id": employee_id,
                "resource": resource,
                "question": user_text,
            }

        # =====================================================
        # 7. SUCCESS
        # =====================================================

        log_audit_event(
            employee_id=employee_id,
            event="AI_RESPONSE_GENERATED",
            details=(
                f"resource={resource}; "
                f"question={user_text}"
            ),
        )

        # =====================================================
        # FINAL PERFORMANCE REPORT
        # =====================================================

        total_time = (
            time.perf_counter() - total_start
        )

        print("")
        print("=" * 60)
        print("AI PIPELINE PERFORMANCE")
        print("=" * 60)

        print(
            f"Resource Detection   : "
            f"{resource_time:.2f}s"
        )

        print(
            f"RBAC Permission      : "
            f"{rbac_time:.2f}s"
        )

        print(
            f"Company Data Lookup  : "
            f"{data_time:.2f}s"
        )

        print(
            f"LLM / Assistant      : "
            f"{llm_time:.2f}s"
        )

        print("-" * 60)

        print(
            f"AI TOTAL             : "
            f"{total_time:.2f}s"
        )

        print("=" * 60)

        # =====================================================
        # RETURN RESULT
        # =====================================================

        return {
            "success": True,
            "authorized": True,
            "employee_id": employee_id,
            "resource": resource,
            "question": user_text,
            "response": answer,
        }