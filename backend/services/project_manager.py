import zipfile
import uuid
from pathlib import Path
from io import BytesIO


WORKSPACE_DIR = Path("workspace")


def extract_project(zip_content: bytes):

    project_id = str(uuid.uuid4())
    project_path = WORKSPACE_DIR / project_id
    project_path.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(BytesIO(zip_content)) as archive:

            files = archive.infolist()

            if len(files) > 500:
                raise ValueError("ZIP contains too many files.")

            total_size = sum(item.file_size for item in files)

            if total_size > 50 * 1024 * 1024:
                raise ValueError("ZIP exceeds the 50 MB extraction limit.")

            extracted_files = []

            for item in files:

                if item.is_dir():
                    continue

                relative_path = Path(item.filename)

                if relative_path.is_absolute() or ".." in relative_path.parts:
                    raise ValueError("Unsafe file path detected.")

                destination = (project_path / relative_path).resolve()

                if not destination.is_relative_to(project_path.resolve()):
                    raise ValueError("Invalid extraction path.")

                destination.parent.mkdir(parents=True, exist_ok=True)

                with archive.open(item) as source:
                    with destination.open("wb") as target:
                        target.write(source.read())

                extracted_files.append(str(relative_path))

        return {
            "project_id": project_id,
            "project_path": str(project_path),
            "files": extracted_files,
            "total_files": len(extracted_files),
            "status": "extracted"
        }

    except Exception:
        import shutil
        shutil.rmtree(project_path, ignore_errors=True)
        raise