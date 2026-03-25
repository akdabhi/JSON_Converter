from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.extractor import extract_from_file

router = APIRouter(tags=["File Extraction"])


@router.post(
    "/upload", summary="Upload a bill/invoice file and extract structured JSON"
)
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a PDF, Image (jpg/jpeg/png), or Excel (csv/xls/xlsx) file.
    Returns fully structured JSON with all invoice/bill data extracted by Claude AI.
    """
    allowed_extensions = (".pdf", ".jpg", ".jpeg", ".png", ".csv", ".xls", ".xlsx")
    filename = file.filename.lower()

    if not filename.endswith(allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}",
        )

    contents = await file.read()

    if len(contents) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        result = await extract_from_file(filename, contents)
        return result
    except RuntimeError as e:
        # e.g. ANTHROPIC_API_KEY not set
        raise HTTPException(status_code=500, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {str(e)}")
