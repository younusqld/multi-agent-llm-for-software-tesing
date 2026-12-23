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

    def start_workflow(self, project_path: str):

        planning_result = self.planner.analyze_project(project_path)

        test_result = self.test_writer.generate_test_plan(planning_result)

        pytest_result = self.test_writer.generate_pytest_file(
            project_path,
            planning_result
        )

        test_file = pytest_result["test_file"]

        debugging_history = []
        repair_history = []

        execution_result = self.executor.execute_tests(test_file, project_path)

        for attempt in range(1, self.MAX_RETRIES + 1):

            if execution_result.get("passed"):
                break

            debugging_result = self.debugger.analyze_failures(
                execution_result
            )

            repair_result = self.repairer.repair_code(
                project_path,
                debugging_result
            )

            debugging_history.append({
                "attempt": attempt,
                "result": debugging_result
            })

            repair_history.append({
                "attempt": attempt,
                "result": repair_result
            })

            if repair_result.get("repair_count", 0) == 0:
                break

            execution_result = self.executor.execute_tests(test_file, project_path)

        return {
            "planning_result": planning_result,
            "test_result": test_result,
            "pytest_result": pytest_result,
            "execution_result": execution_result,
            "debugging_history": debugging_history,
            "repair_history": repair_history,
            "status": "workflow_completed"
        }