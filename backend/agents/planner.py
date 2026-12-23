import ast
from pathlib import Path


class PlannerAgent:

    def analyze_project(self, project_path: str):

        project_dir = Path(project_path)

        project_analysis = []

        for file_path in project_dir.rglob("*.py"):
            if "generated_tests" in file_path.parts or "backup" in file_path.stem.lower():
                continue

            try:
                source_code = file_path.read_text(encoding="utf-8")
                syntax_tree = ast.parse(source_code)

                functions = []

                for node in ast.walk(syntax_tree):

                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

                        functions.append({
                            "name": node.name,
                            "arguments": [
                                arg.arg for arg in node.args.args
                            ],
                            "line": node.lineno
                        })

                project_analysis.append({
                    "file": str(file_path.relative_to(project_dir)),
                    "functions": functions,
                    "total_functions": len(functions),
                    "status": "analysed"
                })

            except SyntaxError as error:

                project_analysis.append({
                    "file": str(file_path.relative_to(project_dir)),
                    "error": str(error),
                    "status": "syntax_error"
                })

        return {
            "project_path": str(project_dir),
            "files_analysed": len(project_analysis),
            "analysis": project_analysis,
            "status": "analysis_completed"
        }