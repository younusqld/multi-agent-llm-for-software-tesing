
import subprocess
import uuid
from pathlib import Path


class ExecutorAgent:

    DOCKER_IMAGE = "major-project-pytest:latest"
    DOCKER_PATH = str(
        Path.home() / "AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe"
    )
    TIMEOUT = 60
    CLEANUP_TIMEOUT = 10

    def execute_tests(self, test_file: str, project_path: str):

        project_dir = Path(project_path).resolve()
        test_path = Path(test_file).resolve()

        # Ensure the project directory exists.
        if not project_dir.is_dir():
            return {
                "status": "invalid_path",
                "passed": False,
                "message": "Project directory does not exist."
            }

        # Ensure the test file is inside the project directory.
        try:
            relative_test_path = test_path.relative_to(project_dir)
        except ValueError:
            return {
                "status": "invalid_path",
                "passed": False,
                "message": "Test file must be inside the project directory."
            }

        if not test_path.is_file():
            return {
                "status": "invalid_path",
                "passed": False,
                "message": "Test file does not exist."
            }

        container_name = f"project-tests-{uuid.uuid4().hex[:12]}"

        command = [
            self.DOCKER_PATH,
"run",
            "--rm",
            "--init",
            "--name", container_name,
            "--network", "none",
            "--memory", "512m",
            "--cpus", "1.0",
            "--pids-limit", "128",
            "--read-only",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--user", "10001:10001",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
            "--mount",
            f"type=bind,source={project_dir},target=/workspace,readonly",
            "--workdir", "/workspace",
            "-e", "PYTHONDONTWRITEBYTECODE=1",
            self.DOCKER_IMAGE,
            "python", "-m", "pytest",
            f"/workspace/{relative_test_path.as_posix()}",
            "-v",
            "-p", "no:cacheprovider"
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.TIMEOUT
            )

            return {
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "passed": result.returncode == 0,
                "status": "completed"
            }

        except subprocess.TimeoutExpired:
            try:
                subprocess.run(
                    [self.DOCKER_PATH, "rm", "-f", container_name],
                    capture_output=True,
                    text=True,
                    timeout=self.CLEANUP_TIMEOUT
                )
            except subprocess.SubprocessError:
                pass

            return {
                "status": "timeout",
                "passed": False,
                "message": "Test execution exceeded 60 seconds."
            }

        except FileNotFoundError:
            return {
                "status": "docker_not_found",
                "passed": False,
                "message": "Docker CLI was not found or Docker could not be started."
            }

        except subprocess.SubprocessError as error:
            return {
                "status": "execution_error",
                "passed": False,
                "message": str(error)
            }