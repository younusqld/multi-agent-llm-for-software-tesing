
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

                if len(arguments) != 2:
                    continue

                test_cases.append({
                    "name": f"test_{function_name}_normal",
                    "function": function_name,
                    "arguments": arguments,
                    "description": f"Test normal input for {function_name}",
                    "type": "normal"
                })

                if function_name == "add":
                    test_cases.append({
                        "name": "test_add_edge",
                        "function": function_name,
                        "arguments": arguments,
                        "description": "Test addition with zero values",
                        "type": "edge"
                    })

                elif function_name == "divide":
                    test_cases.append({
                        "name": "test_divide_by_zero",
                        "function": function_name,
                        "arguments": arguments,
                        "description": "Test division by zero",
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
            f"sys.path.insert(0, {str(project_dir.resolve())!r})",
            ""
        ]

        for file_info in planning_result.get("analysis", []):

            if file_info.get("status") != "analysed":
                continue

            module_name = Path(file_info["file"]).stem

            for function in file_info.get("functions", []):

                function_name = function["name"]

                if function_name in ("add", "divide"):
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

                if len(arguments) != 2:
                    continue

                if function_name == "add":

                    test_code.extend([
                        "def test_add_normal():",
                        "    assert add(2, 3) == 5",
                        "",
                        "def test_add_edge():",
                        "    assert add(0, 0) == 0",
                        ""
                    ])

                elif function_name == "divide":

                    test_code.extend([
                        "def test_divide_normal():",
                        "    assert divide(10, 2) == 5",
                        "",
                        "def test_divide_by_zero():",
                        "    try:",
                        "        divide(10, 0)",
                        "        assert False, 'Expected ZeroDivisionError'",
                        "    except ZeroDivisionError:",
                        "        pass",
                        ""
                    ])

        test_file = test_dir / "test_generated.py"
        test_file.write_text("\n".join(test_code), encoding="utf-8")

        return {
            "test_file": str(test_file),
            "status": "pytest_file_generated"
        }