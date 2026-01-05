import httpx
from typing import Dict, Any
from app.core.config import settings

NOTION_HEADERS = {
    "Authorization": f"Bearer {settings.notion_api_key}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}


async def fetch_database() -> Dict[str, Any]:
    """Fetch database contents from Notion API."""
    url = f"https://api.notion.com/v1/databases/{settings.notion_database_id}/query"
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(url, headers=NOTION_HEADERS, json={})
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise Exception(
                f"Notion API Error: {e.response.status_code} - {e.response.text}"
            )
        return resp.json()
