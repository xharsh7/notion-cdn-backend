"""Services to parse and extract projects from Notion data."""
from typing import Dict, Any, List
from app.core.config import settings
import httpx


async def fetch_all_page_data(page_id: str = None) -> Dict[str, Any]:
    """
    Fetch everything from a Notion page:
    - Page metadata (title, URL, etc.)
    - All blocks/content
    """
    page_id = page_id or settings.notion_database_id
    
    headers = {
        "Authorization": f"Bearer {settings.notion_api_key}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }
    
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # 1. Get page metadata
            page_url = f"https://api.notion.com/v1/pages/{page_id}"
            page_resp = await client.get(page_url, headers=headers)
            page_resp.raise_for_status()
            page_data = page_resp.json()
            
            # 2. Get all blocks/content
            blocks_url = f"https://api.notion.com/v1/blocks/{page_id}/children?page_size=100"
            blocks_resp = await client.get(blocks_url, headers=headers)
            blocks_resp.raise_for_status()
            blocks_data = blocks_resp.json()
            
            # Return combined data
            return {
                "status": "success",
                "page": {
                    "id": page_data.get("id"),
                    "url": page_data.get("url"),
                    "properties": page_data.get("properties", {}),
                    "icon": page_data.get("icon"),
                    "created_time": page_data.get("created_time"),
                    "last_edited_time": page_data.get("last_edited_time"),
                },
                "blocks": {
                    "total": len(blocks_data.get("results", [])),
                    "data": blocks_data.get("results", [])
                }
            }
            
    except httpx.HTTPStatusError as e:
        return {
            "status": "error",
            "code": e.response.status_code,
            "message": e.response.text
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


async def get_block_children(block_id: str) -> Dict[str, Any]:
    """
    Fetch children of a specific block.
    Use this for blocks with has_children: true (column_list, toggle, etc.)
    """
    headers = {
        "Authorization": f"Bearer {settings.notion_api_key}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }
    
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            url = f"https://api.notion.com/v1/blocks/{block_id}/children?page_size=100"
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            
            return {
                "status": "success",
                "block_id": block_id,
                "total": len(data.get("results", [])),
                "children": data.get("results", [])
            }
    except httpx.HTTPStatusError as e:
        return {
            "status": "error",
            "code": e.response.status_code,
            "message": e.response.text
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


async def get_projects(page_id: str = None) -> Dict[str, Any]:
    """
    Extract projects from page blocks.
    
    Projects can be identified by:
    1. Child pages (child_page block type) - PRIMARY
    2. Headings (heading_1, heading_2, heading_3) - SECONDARY
    3. Recursively fetch children from container blocks (column_list, toggle, etc.)
    
    Returns projects formatted as cards with:
    - id, title, type, created_at, updated_at
    """
    data = await fetch_all_page_data(page_id)
    
    if data.get("status") != "success":
        return data
    
    blocks = data.get("blocks", {}).get("data", [])
    projects = []
    
    headers = {
        "Authorization": f"Bearer {settings.notion_api_key}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }
    
    # Extract projects from blocks
    for block in blocks:
        block_type = block.get("type")
        
        # Method 1: Child pages as projects
        if block_type == "child_page":
            project = {
                "id": block.get("id"),
                "title": block.get("child_page", {}).get("title", "Untitled"),
                "type": "child_page",
                "created_at": block.get("created_time"),
                "updated_at": block.get("last_edited_time"),
            }
            projects.append(project)
        
        # Method 2: Headings as project sections
        elif block_type in ["heading_1", "heading_2", "heading_3"]:
            heading_data = block.get(block_type, {})
            rich_text = heading_data.get("rich_text", [])
            
            if rich_text:
                title = rich_text[0].get("plain_text", "Untitled")
                project = {
                    "id": block.get("id"),
                    "title": title,
                    "type": block_type,
                    "created_at": block.get("created_time"),
                    "updated_at": block.get("last_edited_time"),
                    "color": heading_data.get("color"),
                }
                projects.append(project)
        
        # Method 3: Fetch children from container blocks
        elif block.get("has_children") and block_type in ["column_list", "toggle", "synced_block"]:
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    children_url = f"https://api.notion.com/v1/blocks/{block.get('id')}/children?page_size=100"
                    children_resp = await client.get(children_url, headers=headers)
                    children_resp.raise_for_status()
                    children_data = children_resp.json()
                    
                    # Extract child projects
                    for child in children_data.get("results", []):
                        child_type = child.get("type")
                        
                        # Child pages inside containers
                        if child_type == "child_page":
                            project = {
                                "id": child.get("id"),
                                "title": child.get("child_page", {}).get("title", "Untitled"),
                                "type": "child_page",
                                "created_at": child.get("created_time"),
                                "updated_at": child.get("last_edited_time"),
                            }
                            projects.append(project)
                        
                        # Headings inside containers
                        elif child_type in ["heading_1", "heading_2", "heading_3"]:
                            heading_data = child.get(child_type, {})
                            rich_text = heading_data.get("rich_text", [])
                            
                            if rich_text:
                                title = rich_text[0].get("plain_text", "Untitled")
                                project = {
                                    "id": child.get("id"),
                                    "title": title,
                                    "type": child_type,
                                    "created_at": child.get("created_time"),
                                    "updated_at": child.get("last_edited_time"),
                                }
                                projects.append(project)
            except Exception:
                # If we can't fetch children, skip
                pass
    
    return {
        "status": "success",
        "total": len(projects),
        "projects": projects
    }


async def get_project_detail(project_id: str) -> Dict[str, Any]:
    """
    Fetch full details of a specific project/page.
    Returns all blocks and content from the project.
    """
    headers = {
        "Authorization": f"Bearer {settings.notion_api_key}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }
    
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # Get page info
            page_url = f"https://api.notion.com/v1/pages/{project_id}"
            page_resp = await client.get(page_url, headers=headers)
            page_resp.raise_for_status()
            page_data = page_resp.json()
            
            # Get all blocks
            blocks_url = f"https://api.notion.com/v1/blocks/{project_id}/children?page_size=100"
            blocks_resp = await client.get(blocks_url, headers=headers)
            blocks_resp.raise_for_status()
            blocks_data = blocks_resp.json()
            
            return {
                "status": "success",
                "project": {
                    "id": page_data.get("id"),
                    "properties": page_data.get("properties", {}),
                    "url": page_data.get("url"),
                    "icon": page_data.get("icon"),
                    "created_time": page_data.get("created_time"),
                    "last_edited_time": page_data.get("last_edited_time"),
                },
                "blocks": {
                    "total": len(blocks_data.get("results", [])),
                    "data": blocks_data.get("results", [])
                }
            }
            
    except httpx.HTTPStatusError as e:
        return {
            "status": "error",
            "code": e.response.status_code,
            "message": e.response.text
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
