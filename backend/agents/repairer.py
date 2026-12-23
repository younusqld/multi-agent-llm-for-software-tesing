from pathlib import Path
import re


class RepairerAgent:

    def repair_code(self, project_path: str, debugging_result: dict):

        project_dir = Path(project_path)
        repairs = []

        for root_cause in debugging_result.get("root_causes", []):

            if "add" not in root_cause.get("failed_test", "").lower():
                continue

            for file_path in project_dir.rglob("*.py"):

                if "generated_tests" in file_path.parts:
                    continue

                if "backup" in file_path.stem.lower():
                    continue

                source_code = file_path.read_text(encoding="utf-8")

                pattern = r"(^[ \t]*def add\s*\([^)]*\)\s*:\s*\n)([ \t]+)return\s+([^\n#]+)"

                match = re.search(pattern, source_code, re.MULTILINE)

                if not match:
                    continue

                expression = match.group(3).strip()

                if re.fullmatch(r"[a-zA-Z_]\w*\s*-\s*[a-zA-Z_]\w*", expression):

                    repaired_expression = re.sub(
                        r"\s*-\s*",
                        " + ",
                        expression,
                        count=1
                    )

                    repaired_code = (
                        source_code[:match.start(3)]
                        + repaired_expression
                        + source_code[match.end(3):]
                    )

                    file_path.write_text(
                        repaired_code,
                        encoding="utf-8"
                    )

                    repairs.append({
                        "file": str(file_path),
                        "function": "add",
                        "change": "Replaced subtraction with addition",
                        "status": "repaired"
                    })

                    break

        return {
            "repairs": repairs,
            "repair_count": len(repairs),
            "status": "repair_completed" if repairs else "no_repair"
        }