from backend.agents.planner import PlannerAgent
from backend.agents.test_writer import TestWriterAgent
from backend.agents.executor import ExecutorAgent
from backend.agents.debugger import DebuggerAgent


class Orchestrator:

    MAX_RETRIES = 3

    def __init__(self):
        self.planner = PlannerAgent()
        self.test_writer = TestWriterAgent()
        self.executor = ExecutorAgent()
        self.debugger = DebuggerAgent()

    def start_workflow(self, project_path: str):

        # Step 1: Analyse project
        planning_result = self.planner.analyze_project(project_path)

        # Step 2: Generate test cases
        test_result = self.test_writer.generate_test_plan(planning_result)

        # Step 3: Generate Pytest file
        pytest_result = self.test_writer.generate_pytest_file(
            project_path,
            planning_result
        )

        # Step 4: Execute tests
        execution_result = self.executor.execute_tests(
            pytest_result["test_file"]
        )

        # Step 5: Debugging retry control
        debugging_history = []

        for attempt in range(1, self.MAX_RETRIES + 1):

            debugging_result = self.debugger.analyze_failures(
                execution_result
            )

            debugging_history.append({
                "attempt": attempt,
                "result": debugging_result
            })

            if execution_result.get("passed"):
                break

            # Actual code fixing will be integrated later.
            break

        return {
            "planning_result": planning_result,
            "test_result": test_result,
            "pytest_result": pytest_result,
            "execution_result": execution_result,
            "debugging_history": debugging_history,
            "status": "workflow_completed"
        }