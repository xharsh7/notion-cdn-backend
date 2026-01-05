"""API v1 routes."""
from fastapi import APIRouter, Query, HTTPException
from typing import Dict, Any
from app.core.config import settings
from app.services.notion import fetch_all_page_data, get_projects, get_project_detail, get_block_children

router = APIRouter()


@router.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint - API info."""
    return {
        "name": "Notion CDN Backend",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "GET /data": "Fetch all page data and blocks",
            "GET /projects": "Get all projects as cards",
            "GET /projects/{project_id}": "Get specific project details",
            "GET /blocks/{block_id}/children": "Get children of a block (for column_list, toggle, etc.)",
        }
    }


@router.get("/data")
async def get_all_data(
    page_id: str = Query(None, description="Optional: specific page ID to fetch")
) -> Dict[str, Any]:
    """
    Fetch everything from a Notion page.
    
    Returns:
    - Page metadata (title, properties, timestamps)
    - All blocks/content (paragraphs, headings, child_pages, etc.)
    """
    result = await fetch_all_page_data(page_id)
    
    if result.get("status") == "error":
        raise HTTPException(
            status_code=result.get("code", 400),
            detail=result.get("message")
        )
    
    return result


@router.get("/projects")
async def get_all_projects(
    page_id: str = Query(None, description="Optional: specific page ID to fetch projects from")
) -> Dict[str, Any]:
    """
    Get all projects from the page.
    
    Returns projects formatted as cards with:
    - id: Project ID
    - title: Project name
    - type: Block type (child_page, heading_1, column_list, etc.)
    - created_at: Creation timestamp
    - updated_at: Last edit timestamp
    - has_children: Whether block contains children
    
    Perfect for displaying as cards in the frontend.
    """
    result = await get_projects(page_id)
    
    if result.get("status") == "error":
        raise HTTPException(
            status_code=result.get("code", 400),
            detail=result.get("message")
        )
    
    return result


@router.get("/projects/{project_id}")
async def get_project(project_id: str) -> Dict[str, Any]:
    """
    Get detailed information about a specific project.
    
    Returns:
    - Project metadata
    - All blocks/content within the project
    - Can be used for the project detail page
    """
    result = await get_project_detail(project_id)
    
    if result.get("status") == "error":
        raise HTTPException(
            status_code=result.get("code", 400),
            detail=result.get("message")
        )
    
    return result


@router.get("/blocks/{block_id}/children")
async def get_block_children_endpoint(block_id: str) -> Dict[str, Any]:
    """
    Get children of a specific block.
    
    Use this for blocks with has_children: true
    Examples:
    - column_list blocks
    - toggle blocks
    - nested content
    
    Example: GET /blocks/27ba0449-f495-814d-ba43-f41f98eeb39a/children
    """
    result = await get_block_children(block_id)
    
    if result.get("status") == "error":
        raise HTTPException(
            status_code=result.get("code", 400),
            detail=result.get("message")
        )
    
    return result

