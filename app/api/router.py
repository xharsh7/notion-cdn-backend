from typing import Dict, Any, Optional
from fastapi import APIRouter, Query, HTTPException, status
from app.api.service import fetch_all_data, fetch_project_detail

router = APIRouter()


def handle(result: Dict[str, Any]) -> Dict[str, Any]:
    if result.get("status") == "error":
        raise HTTPException(
            status_code=result.get("code", status.HTTP_400_BAD_REQUEST),
            detail=result.get("message"),
        )
    return result


@router.get("/")
async def root():
    return {"name": "Notion API", "version": "1.0"}


@router.get("/data")
async def get_all_data(
    database_id: Optional[str] = Query(None, description="Notion database ID"),
):
    return handle(await fetch_all_data(database_id))


@router.get("/project/{project_id}")
async def get_project_detail(project_id: str):
    return handle(await fetch_project_detail(project_id))
