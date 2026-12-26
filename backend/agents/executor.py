import subprocess
import uuid
from pathlib import Path


class ExecutorAgent:

    DOCKER_IMAGE = "major-project-pytest:latest"
    PLAYWRIGHT_IMAGE = "major-project-playwright:latest"

    DOCKER_PATH = str(
        Path.home() / "AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe"
    )

    TIMEOUT = 60
    PLAYWRIGHT_TIMEOUT = 120
    CLEANUP_TIMEOUT = 10

    PROJECT_ROOT = Path(__file__).resolve().parents[2]

    def execute_tests(
        self,
        test_file: str,
        project_path: str,
        framework: str = "pytest"
    ):

        if framework not in {"pytest", "playwright"}:
            return {
                "status": "unsupported_framework",
                "passed": False,
                "message": f"Unsupported testing framework: {framework}"
            }

        project_dir = Path(project_path).resolve()
        test_path = Path(test_file).resolve()
        workspace_dir = Path("workspace").resolve()

        if (
            not project_dir.is_dir()
            or project_dir == workspace_dir
            or not project_dir.is_relative_to(workspace_dir)
        ):
            return {
                "status": "invalid_path",
                "passed": False,
                "message": "Project must be inside the workspace."
            }

        try:
            relative_test_path = test_path.relative_to(project_dir)
        except ValueError:
            return {
                "status": "invalid_path",
                "passed": False,
                "message": "Test file must be inside the project directory."
            }

        if (
            not test_path.is_file()
            or test_path.suffix.lower() != ".py"
        ):
            return {
                "status": "invalid_path",
                "passed": False,
                "message": "Python test file does not exist or is invalid."
            }

        browser_mode = framework == "playwright"

        image = (
            self.PLAYWRIGHT_IMAGE
            if browser_mode
            else self.DOCKER_IMAGE
        )

        timeout = (
            self.PLAYWRIGHT_TIMEOUT
            if browser_mode
            else self.TIMEOUT
        )

        container_name = f"project-tests-{uuid.uuid4().hex[:12]}"

        command = [
            self.DOCKER_PATH,
            "run",
            "--rm",
            "--init",
            "--name", container_name,
            "--network", "none",
            "--memory", "1g" if browser_mode else "512m",
            "--cpus", "1.0",
            "--pids-limit", "256" if browser_mode else "128",
            "--read-only",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--user", "10001:10001",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=256m"
            if browser_mode else "/tmp:rw,noexec,nosuid,size=64m"
        ]

        if browser_mode:

            profile = self.PROJECT_ROOT / "seccomp_playwright.json"

            runner = (
                self.PROJECT_ROOT
                / "backend/services/playwright_runner.py"
            )

            if not profile.is_file() or not runner.is_file():
                return {
                    "status": "execution_error",
                    "passed": False,
                    "message": "Playwright security profile or runner is missing."
                }

            command.extend([
                "--security-opt", f"seccomp={profile}",
                "--shm-size", "256m",
                "-e", "HOME=/tmp",
                "--mount",
                f"type=bind,source={runner},target=/opt/playwright_runner.py,readonly"
            ])

        command.extend([
            "--mount",
            f"type=bind,source={project_dir},target=/workspace,readonly",
            "--workdir", "/workspace",
            "-e", "PYTHONDONTWRITEBYTECODE=1",
            image
        ])

        container_test_path = (
            f"/workspace/{relative_test_path.as_posix()}"
        )

        if browser_mode:

            command.extend([
                "python",
                "/opt/playwright_runner.py",
                container_test_path
            ])

        else:

            command.extend([
                "python", "-m", "pytest",
                container_test_path,
                "-v",
                "-p", "no:cacheprovider"
            ])

        try:

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout
            )

            return {
                "framework": framework,
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "passed": result.returncode == 0,
                "status": (
                    "execution_error"
                    if result.returncode in {125, 126, 127}
                    else "completed"
                )
            }

        except subprocess.TimeoutExpired:

            try:
                subprocess.run(
                    [self.DOCKER_PATH, "rm", "-f", container_name],
                    capture_output=True,
                    text=True,
                    timeout=self.CLEANUP_TIMEOUT
                )

            except (subprocess.SubprocessError, OSError):
                pass

            return {
                "status": "timeout",
                "passed": False,
                "message": f"Test execution exceeded {timeout} seconds."
            }

        except FileNotFoundError:

            return {
                "status": "docker_not_found",
                "passed": False,
                "message": "Docker CLI was not found."
            }

        except (subprocess.SubprocessError, OSError) as error:

            return {
                "status": "execution_error",
                "passed": False,
                "message": str(error)
            }