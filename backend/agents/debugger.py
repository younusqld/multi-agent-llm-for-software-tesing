import re


class DebuggerAgent:

    MAX_RETRIES = 3

    def analyze_failures(self, execution_result: dict):

        if execution_result.get("passed"):
            return {
                "has_errors": False,
                "message": "All tests passed. No debugging required."
            }

        output = (
            execution_result.get("stdout", "")
            + "\n"
            + execution_result.get("stderr", "")
        )

        failed_tests = re.findall(
            r"FAILED\s+([^\s]+::[^\s]+)",
            output
        )
        assertion_errors = re.findall(
            r"E\s+assert\s+(.+?)\s*==\s*(.+)",
            output
        )

        failure_details = []

        for actual, expected in assertion_errors:
            failure_details.append({
                "actual_value": actual.strip(),
                "expected_value": expected.strip()
            })

        return {
            "has_errors": True,
            "failed_tests": failed_tests,
            "failure_details": failure_details,
            "failure_output": output,
            "suggestion": "Analyse the failure and identify the root cause.",
            "max_retries": self.MAX_RETRIES,
            "status": "analysis_required"
        }