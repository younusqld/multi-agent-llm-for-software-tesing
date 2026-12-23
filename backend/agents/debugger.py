
import re


class DebuggerAgent:

    MAX_RETRIES = 3

    def analyze_failures(self, execution_result: dict):

        if execution_result.get("passed"):
            return {
                "has_errors": False,
                "message": "All tests passed. No debugging required.",
                "status": "success"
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

        root_causes = []

        for failed_test in failed_tests:

            test_name = failed_test.split("::")[-1]

            if "add" in test_name.lower():

                root_causes.append({
                    "failed_test": test_name,
                    "possible_cause": (
                        "The addition function may be using an "
                        "incorrect arithmetic operator."
                    ),
                    "suggestion": (
                        "Check whether add() uses the + operator "
                        "instead of another operator."
                    )
                })

            elif "divide" in test_name.lower():

                root_causes.append({
                    "failed_test": test_name,
                    "possible_cause": (
                        "The division function may contain an "
                        "incorrect calculation or zero-handling logic."
                    ),
                    "suggestion": (
                        "Check the division operator and handling "
                        "of zero as the denominator."
                    )
                })

            else:

                root_causes.append({
                    "failed_test": test_name,
                    "possible_cause": (
                        "The function output does not match "
                        "the expected test result."
                    ),
                    "suggestion": (
                        "Inspect the function implementation and "
                        "the failed assertion."
                    )
                })

        return {
            "has_errors": True,
            "failed_tests": failed_tests,
            "failure_details": failure_details,
            "root_causes": root_causes,
            "failure_output": output,
            "max_retries": self.MAX_RETRIES,
            "status": "analysis_completed"
        }