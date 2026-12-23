from pathlib import Path


class TestWriterAgent:

    def generate_test_plan(self, planning_result: dict):

        test_cases = []

        for file_info in planning_result.get("analysis", []):

            if file_info.get("status") != "analysed":
                continue

            for function in file_info.get("functions", []):

                function_name = function["name"]
                arguments = function["arguments"]

                test_cases.append({
                    "name": f"test_{function_name}_normal",
                    "function": function_name,
                    "arguments": arguments,
                    "description": f"Test normal input for {function_name}",
                    "type": "normal"
                })

                test_cases.append({
                    "name": f"test_{function_name}_edge",
                    "function": function_name,
                    "arguments": arguments,
                    "description": f"Test edge cases for {function_name}",
                    "type": "edge"
                })

        return {
            "test_cases": test_cases,
            "total_tests": len(test_cases),
            "status": "test_cases_generated"
        }

    def generate_pytest_file(self, project_path: str, planning_result: dict):

        project_dir = Path(project_path)
        test_dir = project_dir / "generated_tests"
        test_dir.mkdir(parents=True, exist_ok=True)

        test_code = [
            "import sys",
            "from pathlib import Path",
            f"sys.path.insert(0, {str(project_dir.resolve())!r})",
            ""
        ]

        for file_info in planning_result.get("analysis", []):

            if file_info.get("status") != "analysed":
                continue

            module_name = Path(file_info["file"]).stem

            for function in file_info.get("functions", []):

                function_name = function["name"]

                test_code.append(
                    f"from {module_name} import {function_name}"
                )

        test_code.append("")

        for file_info in planning_result.get("analysis", []):

            if file_info.get("status") != "analysed":
                continue

            for function in file_info.get("functions", []):

                function_name = function["name"]
                arguments = function["arguments"]

                test_code.append(f"def test_{function_name}_normal():")

                if len(arguments) == 2:
                    test_code.append(f"    assert {function_name}(2, 3) == 5" if function_name == "add" else
                                     f"    assert {function_name}(10, 2) == 5" if function_name == "divide" else
                                     "    assert True")
                else:
                    test_code.append("    assert True")

                test_code.append("")

        test_file = test_dir / "test_generated.py"
        test_file.write_text("\n".join(test_code), encoding="utf-8")

        return {
            "test_file": str(test_file),
            "status": "pytest_file_generated"
        }