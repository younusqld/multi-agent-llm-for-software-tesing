
import json
import os
import subprocess
from pathlib import Path


class TirionService:

    TIMEOUT = 120

    def __init__(self):

        self.tirion_path = (
            Path(os.environ["LOCALAPPDATA"])
            / "Programs"
            / "tirion"
            / "tirion.exe"
        )

    def generate(self, prompt: str):

        if not self.tirion_path.is_file():
            return {
                "status": "error",
                "error": "Tirion executable not found"
            }

        command = [
            str(self.tirion_path),
            "--prompt", prompt,
            "--format", "result-json",
            "--quiet",
            "--timeout", str(self.TIMEOUT),
            "--mode", "ask",
            "--access", "manual",
            "--shell-sandbox", "required",
            "--prompt-permission-mode", "fail-on-ask"
        ]

        try:

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=self.TIMEOUT + 15
            )

            if result.returncode != 0:
                return {
                    "status": "error",
                    "exit_code": result.returncode,
                    "error": result.stderr.strip()
                }

            response = json.loads(result.stdout)

            if (
                response.get("outcome", {}).get("status")
                != "completed"
                or response.get("exit_code") != 0
            ):
                return {
                    "status": "error",
                    "error": "Tirion execution did not complete"
                }

            if response.get("sandbox_degraded") or response.get(
                "approval_bypass"
            ):
                return {
                    "status": "error",
                    "error": "Tirion security requirements not met"
                }

            final_text = response.get("final_text")

            if not isinstance(final_text, str) or not final_text.strip():
                return {
                    "status": "error",
                    "error": "Empty or invalid model response"
                }

            return {
                "status": "success",
                "response": final_text,
                "session_id": response.get("session_id"),
                "provider": response.get("provider"),
                "model": response.get("effective_model"),
                "usage": response.get("usage", {}).get("turn", {})
            }

        except subprocess.TimeoutExpired:

            return {
                "status": "error",
                "error": "Tirion execution timed out"
            }

        except json.JSONDecodeError:

            return {
                "status": "error",
                "error": "Invalid JSON response from Tirion"
            }

        except OSError as error:

            return {
                "status": "error",
                "error": str(error)
            }
