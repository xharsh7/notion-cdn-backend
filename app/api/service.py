from typing import Dict, Any, Optional, List
import httpx
from app.core.config import settings


HEADERS = {
    "Authorization": f"Bearer {settings.notion_api_key}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}


MAX_DEPTH = 6   # safety guard


# -------------------------------------------------
# Normalize Notion properties
# -------------------------------------------------

def normalize_properties(props: Dict[str, Any]) -> Dict[str, Any]:
    data = {}
    for name, prop in props.items():
        t = prop["type"]

        if t == "title":
            data[name] = "".join(x["plain_text"] for x in prop["title"])
        elif t == "rich_text":
            data[name] = "".join(x["plain_text"] for x in prop["rich_text"])
        elif t == "select":
            data[name] = prop["select"]["name"] if prop["select"] else None
        elif t == "multi_select":
            data[name] = [x["name"] for x in prop["multi_select"]]
        elif t == "number":
            data[name] = prop["number"]
        elif t == "checkbox":
            data[name] = prop["checkbox"]
        elif t == "url":
            data[name] = prop["url"]
        elif t == "date":
            data[name] = prop["date"]
    return data


# -------------------------------------------------
# Resolve child database into real pages
# -------------------------------------------------

async def _resolve_child_database(block: Dict[str, Any], client: httpx.AsyncClient):
    db_id = block["id"]

    resp = await client.post(
        f"https://api.notion.com/v1/databases/{db_id}/query",
        headers=HEADERS,
        json={},
    )
    resp.raise_for_status()

    pages = []
    for row in resp.json().get("results", []):
        pages.append({
            "id": row["id"],
            "created_at": row["created_time"],
            "updated_at": row["last_edited_time"],
            "properties": normalize_properties(row["properties"]),
            "is_navigable": True
        })

    return pages


# -------------------------------------------------
# Recursively fetch blocks
# -------------------------------------------------

async def _fetch_blocks_recursive(
    block_id: str,
    client: httpx.AsyncClient,
    depth: int = 0
) -> List[Dict[str, Any]]:

    if depth >= MAX_DEPTH:
        return []

    blocks: List[Dict[str, Any]] = []
    cursor: Optional[str] = None

    while True:
        params = {"page_size": 100}
        if cursor:
            params["start_cursor"] = cursor

        resp = await client.get(
            f"https://api.notion.com/v1/blocks/{block_id}/children",
            headers=HEADERS,
            params=params,
        )
        resp.raise_for_status()

        data = resp.json()

        for block in data.get("results", []):

            block["is_navigable"] = block["type"] in ("child_page", "child_database")

            if block["type"] == "child_database":
                block["rows"] = await _resolve_child_database(block, client)

            if block.get("has_children"):
                block["children"] = await _fetch_blocks_recursive(block["id"], client, depth + 1)

            blocks.append(block)

        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")

    return blocks


# -------------------------------------------------
# GET /data
# -------------------------------------------------

async def fetch_all_data(database_id: Optional[str] = None) -> Dict[str, Any]:
    database_id = database_id or settings.notion_database_id
    if not database_id:
        return {"status": "error", "code": 400, "message": "Missing Notion database ID"}

    database_id = database_id.replace("-", "")

    async with httpx.AsyncClient(timeout=15) as client:

        db_resp = await client.get(
            f"https://api.notion.com/v1/databases/{database_id}",
            headers=HEADERS,
        )
        if db_resp.status_code != 200:
            return {"status": "error", "code": db_resp.status_code, "message": db_resp.text}

        database = db_resp.json()

        query_resp = await client.post(
            f"https://api.notion.com/v1/databases/{database_id}/query",
            headers=HEADERS,
            json={},
        )
        if query_resp.status_code != 200:
            return {"status": "error", "code": query_resp.status_code, "message": query_resp.text}

        rows = query_resp.json().get("results", [])

        data = []
        for row in rows:
            data.append({
                "id": row["id"],
                "created_at": row["created_time"],
                "updated_at": row["last_edited_time"],
                "title": normalize_properties(row["properties"]).get("project", ""),
                "properties": normalize_properties(row["properties"]),
                "is_navigable": True
            })

        return {
            "status": "success",
            "database": database["title"][0]["plain_text"],
            "total": len(data),
            "rows": data,
        }


# -------------------------------------------------
# GET /project/{id}
# -------------------------------------------------

async def fetch_project_detail(project_id: str) -> Dict[str, Any]:
    async with httpx.AsyncClient(timeout=15) as client:

        page_resp = await client.get(
            f"https://api.notion.com/v1/pages/{project_id}",
            headers=HEADERS,
        )
        if page_resp.status_code != 200:
            return {"status": "error", "code": page_resp.status_code, "message": page_resp.text}

        page = page_resp.json()
        content = await _fetch_blocks_recursive(project_id, client)

        return {
            "status": "success",
            "project": {
                "id": page["id"],
                "created_at": page["created_time"],
                "updated_at": page["last_edited_time"],
                "properties": normalize_properties(page["properties"]),
                "content": content,
            },
        }
