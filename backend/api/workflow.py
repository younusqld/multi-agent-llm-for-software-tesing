from fastapi import APIRouter
from backend.core.orchestrator import Orchestrator

router = APIRouter()
orchestrator = Orchestrator()


@router.post("/start")
def start_workflow(project_path: str):
    result = orchestrator.start_workflow(project_path)
    return result