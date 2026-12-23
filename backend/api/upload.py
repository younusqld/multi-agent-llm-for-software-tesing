import zipfile

from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.services.project_manager import extract_project

router = APIRouter()

MAX_UPLOAD_SIZE = 50 * 1024 * 1024


@router.post("/upload")
async def upload_project(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a ZIP file."
        )

    content = await file.read(MAX_UPLOAD_SIZE + 1)

    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Uploaded ZIP exceeds the 50 MB limit."
        )

    try:
        result = extract_project(content)
        return result

    except (ValueError, zipfile.BadZipFile) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:
        await file.close()