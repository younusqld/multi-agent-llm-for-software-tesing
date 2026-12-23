from fastapi import FastAPI
from backend.api.workflow import router as workflow_router
from backend.api.upload import router as upload_router

app = FastAPI(
    title="Multi-Agent Software Testing and Debugging",
    description="An LLM-based multi-agent system for automated software testing and debugging.",
    version="1.0.0",
)

app.include_router(
    workflow_router,
    prefix="/workflow",
    tags=["Workflow"]
)


@app.get("/")
def root():
    return {
        "message": "Multi-Agent Software Testing and Debugging API is running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}

app.include_router(
    upload_router,
    prefix="/project",
    tags=["Project Upload"]
)