import re
from pathlib import Path

from backend.agents.planner import PlannerAgent
from backend.agents.test_writer import TestWriterAgent
from backend.agents.executor import ExecutorAgent
from backend.agents.debugger import DebuggerAgent
from backend.agents.repairer import RepairerAgent


class Orchestrator:

    MAX_RETRIES = 3

    def __init__(self):
        self.planner = PlannerAgent()
        self.test_writer = TestWriterAgent()
        self.executor = ExecutorAgent()
        self.debugger = DebuggerAgent()
        self.repairer = RepairerAgent()

    @staticmethod
    def _failed_tests(execution_result):

        output = (
            execution_result.get("stdout", "")
            + "\n"
            + execution_result.get("stderr", "")
        )

        return {
            match.split(" - ", 1)[0].strip()
            for match in re.findall(
                r"(?m)^FAILED[ \t]+(.+)$",
                output
            )
        }

    @staticmethod
    def _rollback_repairs(project_path, repair_result):

        project_dir = Path(project_path).resolve()
        backup_root = project_dir / ".repair_backups"

        errors = []
        restored = []

        for repair in reversed(repair_result["repairs"]):

            try:

                file_path = Path(repair["file"])
                backup_path = Path(repair["backup_file"])

                if (
                    file_path.is_symlink()
                    or backup_path.is_symlink()
                    or backup_root.is_symlink()
                ):
                    raise ValueError("Unsafe rollback path")

                file_path = file_path.resolve()
                backup_path = backup_path.resolve()

                if (
                    not file_path.is_relative_to(project_dir)
                    or file_path.is_relative_to(backup_root)
                    or not backup_path.is_relative_to(backup_root)
                ):
                    raise ValueError("Invalid rollback path")

                relative_backup = backup_path.relative_to(
                    backup_root
                )

                if Path(*relative_backup.parts[1:]) != file_path.relative_to(project_dir):
                    raise ValueError(
                        "Backup does not match source file"
                    )

                original = backup_path.read_bytes()
                file_path.write_bytes(original)

                restored.append(str(file_path))

            except (
                KeyError, ValueError, TypeError, OSError
            ) as error:

                errors.append(str(error))

        return {
            "status": (
                "rollback_failed"
                if errors
                else "rollback_completed"
            ),
            "restored_files": restored,
            "errors": errors
        }

    def start_workflow(self, project_path: str):

        debugging_history = []
        repair_history = []

        planning_result = self.planner.analyze_project(
            project_path
        )

        if not planning_result.get("llm_analysis"):

            return {
                "planning_result": planning_result,
                "test_result": None,
                "pytest_result": None,
                "execution_result": None,
                "debugging_history": debugging_history,
                "repair_history": repair_history,
                "status": "planning_failed"
            }

        test_result = self.test_writer.generate_tests(
            project_path,
            planning_result
        )

        if test_result.get("status") != "tests_generated":

            return {
                "planning_result": planning_result,
                "test_result": test_result,
                "pytest_result": None,
                "execution_result": None,
                "debugging_history": debugging_history,
                "repair_history": repair_history,
                "status": "test_generation_failed"
            }

        test_file = test_result["test_file"]
        framework = test_result["framework"]

        pytest_result = {
            "test_file": test_file,
            "status": "pytest_file_generated"
        }

        review_tests = {
            case["name"]
            for case in test_result.get("test_cases", [])
            if case.get("review_required")
        }

        execution_result = self.executor.execute_tests(
            test_file,
            project_path,
            framework=framework
        )

        workflow_status = None

        for attempt in range(1, self.MAX_RETRIES + 1):

            if execution_result.get("passed"):
                break

            if (
                execution_result.get("status") != "completed"
                or execution_result.get("return_code") != 1
                or not self._failed_tests(execution_result)
            ):
                break

            debugging_result = self.debugger.analyze_failures(
                execution_result,
                project_path,
                test_file
            )

            debugging_history.append({
                "attempt": attempt,
                "result": debugging_result
            })

            if debugging_result.get("status") != "analysis_completed":
                break

            candidates = [
                cause
                for cause in debugging_result.get(
                    "repair_candidates", []
                )
                if cause["test_id"].rsplit("::", 1)[-1].split("[", 1)[0]
                not in review_tests
            ]

            if not candidates:
                break

            repair_input = {
                **debugging_result,
                "repair_candidates": candidates
            }

            repair_result = self.repairer.repair_code(
                project_path,
                repair_input
            )

            repair_entry = {
                "attempt": attempt,
                "result": repair_result
            }

            repair_history.append(repair_entry)

            if repair_result.get("status") == "rollback_failed":
                workflow_status = "rollback_failed"
                break

            if repair_result.get("repair_count", 0) == 0:
                break

            try:

                retest_result = self.executor.execute_tests(
                    test_file,
                    project_path,
                    framework=framework
                )

            except Exception as error:

                retest_result = {
                    "status": "execution_error",
                    "passed": False,
                    "error": str(error)
                }

            repair_entry["retest_result"] = retest_result

            if (
                retest_result.get("status") == "completed"
                and retest_result.get("passed")
                and retest_result.get("return_code") == 0
            ):
                repair_entry["accepted"] = True
                execution_result = retest_result
                break

            before = self._failed_tests(execution_result)
            after = self._failed_tests(retest_result)

            if (
                retest_result.get("status") == "completed"
                and retest_result.get("return_code") == 1
                and after
                and after < before
            ):
                repair_entry["accepted"] = True
                execution_result = retest_result
                continue

            repair_entry["accepted"] = False

            rollback_result = self._rollback_repairs(
                project_path,
                repair_result
            )

            repair_entry["rollback"] = rollback_result

            if rollback_result["status"] == "rollback_failed":
                workflow_status = "rollback_failed"

            elif (
                retest_result.get("status") != "completed"
                or retest_result.get("return_code") != 1
                or not after
            ):
                workflow_status = "execution_error"

            break

        if workflow_status is None:

            if execution_result.get("passed"):
                workflow_status = "success"

            elif (
                execution_result.get("status") != "completed"
                or execution_result.get("return_code") != 1
                or not self._failed_tests(execution_result)
            ):
                workflow_status = "execution_error"

            else:
                workflow_status = "tests_failed"

        return {
            "planning_result": planning_result,
            "test_result": test_result,
            "pytest_result": pytest_result,
            "execution_result": execution_result,
            "debugging_history": debugging_history,
            "repair_history": repair_history,
            "status": workflow_status
        }