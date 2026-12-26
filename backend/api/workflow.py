import logging
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from backend.core.orchestrator import Orchestrator
from backend.services.report_manager import create_report, get_report


router = APIRouter()
orchestrator = Orchestrator()
logger = logging.getLogger(__name__)

WORKSPACE_DIR = (
    Path(__file__).resolve().parents[2] / "workspace"
).resolve()


@router.post("/start")
def start_workflow(project_path: str):

    try:
        project = Path(project_path).resolve()
    except (OSError, RuntimeError):
        raise HTTPException(status_code=400, detail="Invalid project path")

    if project.parent != WORKSPACE_DIR or not project.is_dir():
        raise HTTPException(
            status_code=400,
            detail="Project must be inside the workspace directory"
        )

    result = orchestrator.start_workflow(str(project))

    try:
        result["report"] = create_report(str(project), result)
    except (OSError, TypeError, ValueError):
        logger.exception("Report generation failed")
        result["report"] = {
            "status": "save_failed",
            "error": "Report could not be saved"
        }

    return result


def read_saved_report(report_id):
    try:
        return get_report(str(report_id))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Report not found")


@router.get("/reports/{report_id}")
def view_report(report_id: UUID):
    return read_saved_report(report_id)


@router.get("/reports/{report_id}/download")
def download_report(report_id: UUID):
    report = read_saved_report(report_id)

    return JSONResponse(
        content=report,
        headers={
            "Content-Disposition":
                f'attachment; filename="report-{report_id}.json"'
        }
    )
