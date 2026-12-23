import subprocess
import sys


class ExecutorAgent:

    def execute_tests(self, test_file: str):

        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    test_file,
                    "-v"
                ],
                capture_output=True,
                text=True,
                timeout=60
            )

            return {
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "passed": result.returncode == 0,
                "status": "completed"
            }

        except subprocess.TimeoutExpired:
            return {
                "status": "timeout",
                "message": "Test execution exceeded 60 seconds."
            }