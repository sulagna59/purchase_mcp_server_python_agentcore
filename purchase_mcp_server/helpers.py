import asyncio
import json
import logging
import math
import random
import re
import string
import time
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from .config import config
from .db import get_db, typesense_export

logger = logging.getLogger("purchase-mcp-server")

# ---------------------------------------------------------------------------
# Shared HTTP client
# ---------------------------------------------------------------------------
_http_client: httpx.AsyncClient | None = None


def _get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(timeout=30.0)
    return _http_client


# ---------------------------------------------------------------------------
# QA Details
# ---------------------------------------------------------------------------

async def fetch_qa_details(
    imo: str | int,
    qa_id: int,
    db_name: str = "",
    mongo_uri: str = "",
    collection_name: str = "vesselinfos",
) -> dict[str, Any]:
    db_name = db_name or config.qa_db_name
    mongo_uri = mongo_uri or config.qa_mongo_uri

    db = await get_db(mongo_uri, db_name)
    collection = db[collection_name]

    query = {"imo": int(imo), "questionNo": qa_id}
    projection = {"_id": 0, "imo": 1, "vesselName": 1, "refreshDate": 1, "answer": 1, "detailedAnswer": 1}

    doc = await collection.find_one(query, projection)

    res: dict[str, Any] = {
        "imo": int(imo),
        "vesselName": doc.get("vesselName") if doc else None,
        "refreshDate": doc.get("refreshDate") if doc else None,
        "answer": doc.get("answer") if doc else None,
        "detailedAnswer": doc.get("detailedAnswer") if doc else None,
        "Artifactlink": None,
    }

    if res["refreshDate"]:
        try:
            dt = datetime.fromisoformat(str(res["refreshDate"]).replace("Z", "+00:00"))
            res["refreshDate"] = dt.strftime("%d %b %Y")
        except Exception:
            pass

    if res["answer"]:
        res["answer"] = await add_component_data(res["answer"], str(imo), db_name, mongo_uri)

    try:
        res["Artifactlink"] = await get_vessel_qna_snapshot(str(imo), str(qa_id))
    except Exception:
        res["Artifactlink"] = None

    return res


async def fetch_qa_details_and_create_response(
    imo: str | int,
    question_no: int,
    function_name: str,
    db_name: str = "",
    mongo_uri: str = "",
    collection_name: str = "vesselinfos",
) -> list[dict[str, Any]]:
    result = await fetch_qa_details(imo, question_no, db_name, mongo_uri, collection_name)
    link = result.get("Artifactlink")
    artifact_data = get_artifact(function_name, link or "")

    detailed = f"\n\n{result['detailedAnswer']}" if result.get("detailedAnswer") else ""
    art_link_text = f"\n\nArtifact Link: {link}" if link else ""

    content = {"type": "text", "text": f"{result.get('answer') or 'No data available'}{detailed}{art_link_text}"}
    artifact = {"type": "text", "text": json.dumps(artifact_data, indent=2)}
    return [content, artifact]


# ---------------------------------------------------------------------------
# Component Data
# ---------------------------------------------------------------------------

async def get_component_data(
    component_id: str,
    db_name: str,
    mongo_uri: str,
    collection_name: str = "vesselinfocomponents",
) -> str:
    match = re.match(r"^(\d+)_(\d+)_(\d+)$", component_id)
    if not match:
        return f"Invalid component_id format: {component_id}"

    component_number, question_number, imo = match.groups()
    component_no = f"{component_number}_{question_number}_{imo}"

    db = await get_db(mongo_uri, db_name)
    collection = db[collection_name]

    doc = await collection.find_one({"componentNo": component_no})
    if not doc:
        return f"No component found for ID: {component_id}"

    data = doc.get("data")
    if not data:
        return "No data found in the table component"

    headers_raw = data.get("headers")
    body = data.get("body")
    if not headers_raw or not isinstance(headers_raw, list):
        return "No headers found in the table component"
    if not body or not isinstance(body, list):
        return "No body data found in the table component"

    headers = [h["name"] for h in headers_raw if h and h.get("name") != "lineitem"]

    md = "| " + " | ".join(headers) + " |\n"
    md += "| " + " | ".join("---" for _ in headers) + " |\n"

    for row in body:
        cells = []
        for cell in row:
            if cell is None or (isinstance(cell, dict) and cell.get("lineitem")):
                continue
            if isinstance(cell, dict):
                if cell.get("value") and cell.get("link"):
                    cells.append(f"[{cell['value']}]({cell['link']})")
                elif cell.get("status") and cell.get("color"):
                    cells.append(str(cell["status"]))
                else:
                    cells.append(str(cell))
            else:
                cells.append(str(cell))
        md += "| " + " | ".join(cells) + " |\n"

    return md


async def add_component_data(answer: str, imo: str, db_name: str, mongo_uri: str) -> str:
    pattern = r"https[^/]+/chat/ag-grid-table\?component=(\d+_\d+)"
    matches = list(re.finditer(pattern, answer))

    result = answer
    for m in matches:
        component = m.group(1)
        try:
            replacement = await get_component_data(f"{component}_{imo}", db_name, mongo_uri)
            result = result.replace(m.group(0), replacement)
        except Exception as e:
            logger.error("Error replacing component data: %s", e)
    return result


# ---------------------------------------------------------------------------
# HTTP API helpers
# ---------------------------------------------------------------------------

async def get_vessel_qna_snapshot(imo: str, question_no: str) -> Any:
    url = f"{config.snapshot_url}/{imo}/{question_no}"
    headers = {"Authorization": f"Bearer {config.jwt_token}"}
    try:
        client = _get_http_client()
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        return data.get("resultData", data) if isinstance(data, dict) else data
    except Exception as e:
        logger.error("Error fetching QnA snapshot for IMO %s Q%s: %s", imo, question_no, e)
        return None


async def get_data_link(data: list[Any]) -> str:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {config.jwt_token}",
    }
    client = _get_http_client()
    resp = await client.post(config.snapshot_url, json={"data": data}, headers=headers)
    resp.raise_for_status()
    result = resp.json()
    if result.get("status") == "OK":
        return result["resultData"]
    raise ValueError(f"Failed to get data link: {result.get('status')}")


# ---------------------------------------------------------------------------
# Artifact builder
# ---------------------------------------------------------------------------

def get_artifact(tool_name: str, link: str) -> dict[str, Any]:
    rand_id = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
    timestamp = int(time.time())
    return {
        "id": f"msg_browser_{rand_id}",
        "parentTaskId": f"task_{tool_name}_{rand_id}",
        "timestamp": timestamp,
        "agent": {"id": "agent_siya_browser", "name": "SIYA", "type": "qna"},
        "messageType": "action",
        "action": {
            "tool": "browser",
            "operation": "browsing",
            "params": {
                "url": link,
                "pageTitle": f"Tool response for {tool_name}",
                "visual": {"icon": "browser", "color": "#2D8CFF"},
                "stream": {"type": "vnc", "streamId": "stream_browser_1", "target": "browser"},
            },
        },
        "content": f"Viewed page: {tool_name}",
        "artifacts": [
            {
                "id": f"artifact_webpage_{int(time.time() * 1000)}_{random.randint(0, 999)}",
                "type": "browser_view",
                "content": {
                    "url": link,
                    "title": tool_name,
                    "screenshot": "",
                    "textContent": f"Observed output of cmd `{tool_name}` executed:",
                    "extractedInfo": {},
                },
                "metadata": {
                    "domainName": "example.com",
                    "visitTimestamp": int(time.time() * 1000),
                    "category": "web_page",
                },
            }
        ],
        "status": "completed",
    }


# ---------------------------------------------------------------------------
# Date conversion
# ---------------------------------------------------------------------------

PURCHASE_DATE_FIELDS = [
    "purchaseRequisitionDate", "purchaseOrderIssuedDate", "orderReadinessDate",
    "date", "poDate", "expenseDate",
    "inspectionTargetDate", "reportDate", "closingDate", "targetDate",
    "nextDueDate", "extendedDate",
]


def convert_unix_dates(document: dict[str, Any]) -> dict[str, Any]:
    result = {**document}
    for field in PURCHASE_DATE_FIELDS:
        value = result.get(field)
        if isinstance(value, (int, float)) and math.isfinite(value):
            result[field] = datetime.fromtimestamp(value, tz=timezone.utc).isoformat()
    return result


def convert_dates_in_filter(filter_by: str, date_fields: list[str]) -> str:
    for field in date_fields:
        for op in [":>=", ":<=", ":>", ":<", ":"]:
            escaped_op = re.escape(op)
            pattern = rf"{re.escape(field)}{escaped_op}(\d{{4}}-\d{{2}}-\d{{2}})"

            def _replace(m: re.Match) -> str:
                try:
                    ts = int(datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
                    return f"{field}{op}{ts}"
                except Exception:
                    return m.group(0)

            filter_by = re.sub(pattern, _replace, filter_by)
    return filter_by


# ---------------------------------------------------------------------------
# CSV conversion
# ---------------------------------------------------------------------------

def convert_to_csv(data: list[dict[str, Any]]) -> str:
    if not data:
        return ""

    headers = list(data[0].keys())

    def escape_csv(value: Any) -> str:
        s = str(value) if value is not None else ""
        if any(c in s for c in ['"', ",", "\n"]):
            return f'"{s.replace(chr(34), chr(34)+chr(34))}"'
        return s

    rows = [",".join(headers)]
    for doc in data:
        rows.append(",".join(escape_csv(doc.get(h)) for h in headers))
    return "\n".join(rows)


# ---------------------------------------------------------------------------
# Typesense result processing
# ---------------------------------------------------------------------------

async def process_typesense_results(
    search_result: dict[str, Any],
    tool_name: str,
) -> str:
    if not search_result or not search_result.get("hits"):
        return "No records found for the specified criteria."

    documents = []
    for hit in search_result.get("hits", []):
        doc = hit.get("document")
        if not doc:
            continue
        doc = {k: v for k, v in doc.items() if k != "embedding"}
        doc = convert_unix_dates(doc)
        documents.append(doc)

    try:
        data_link = await get_data_link(documents)
    except Exception:
        data_link = ""

    formatted = {
        "found": search_result.get("found", 0),
        "out_of": search_result.get("out_of", 0),
        "page": search_result.get("page", 1),
        "hits": documents,
        "artifactLink": data_link,
    }

    artifact_data = get_artifact(tool_name, data_link)
    return json.dumps({"content": formatted, "artifact": artifact_data}, indent=2)


# ---------------------------------------------------------------------------
# Fleet IMO lookup
# ---------------------------------------------------------------------------

async def get_vessel_imo_list_from_fleet(
    fleet_imo: int,
    db_name: str = "",
    mongo_uri: str = "",
    collection_name: str = "common_group_details",
) -> list[int]:
    db_name = db_name or config.group_details_db_name
    mongo_uri = mongo_uri or config.group_details_mongo_uri

    db = await get_db(mongo_uri, db_name)
    collection = db[collection_name]
    doc = await collection.find_one({"imo": fleet_imo})
    if doc and isinstance(doc.get("imoList"), list):
        return doc["imoList"]
    return []


# ---------------------------------------------------------------------------
# Generic Typesense export
# ---------------------------------------------------------------------------

async def export_data_for_imo_list_generic(
    collection_name: str,
    imo_list: list[int],
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    date_field: Optional[str] = None,
    exclude_fields: str = "",
    timestamp_fields: Optional[list[str]] = None,
) -> list[dict[str, Any]]:
    timestamp_fields = timestamp_fields or []

    def date_to_ts(date_str: str) -> int:
        return int(datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())

    filter_parts = [f"imo:[{','.join(str(i) for i in imo_list)}]"]
    if start_date and date_field:
        filter_parts.append(f"{date_field}:>={date_to_ts(start_date)}")
    if end_date and date_field:
        filter_parts.append(f"{date_field}:<={date_to_ts(end_date)}")

    filter_by = " && ".join(filter_parts)

    try:
        export_result = await typesense_export(collection_name, {
            "filter_by": filter_by,
            "exclude_fields": exclude_fields,
        })

        if isinstance(export_result, bytes):
            export_result = export_result.decode("utf-8")
        export_str = str(export_result)

        documents = []
        for line in export_str.split("\n"):
            line = line.strip()
            if line:
                documents.append(json.loads(line))

        for doc in documents:
            for field in timestamp_fields:
                if field in doc and isinstance(doc[field], (int, float)):
                    try:
                        doc[field] = datetime.fromtimestamp(doc[field], tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                    except Exception:
                        pass
        return documents
    except Exception as e:
        logger.error("Error exporting data from '%s': %s", collection_name, e)
        return []


# ---------------------------------------------------------------------------
# Combined mongotools helpers
# ---------------------------------------------------------------------------

async def combined_mongotools_with_single_category_mapping(
    args: dict[str, Any],
    all_questions: list[int],
    tool_name_prefix: str,
    question_mappings: dict[int, str],
    qa_db_name: str = "",
    qa_mongo_uri: str = "",
) -> str:
    imo = args.get("imo")
    question_no = args.get("question_no")

    if not imo:
        raise ValueError("IMO number is required")

    questions_to_fetch = [question_no] if question_no else all_questions
    allowed = set(all_questions)
    if question_no and question_no not in allowed:
        return f"Invalid questionNo: {question_no}. Allowed values are: {', '.join(str(q) for q in all_questions)}"

    qa_db_name = qa_db_name or config.qa_db_name
    qa_mongo_uri = qa_mongo_uri or config.qa_mongo_uri

    summary_text = (
        f"{' - ' + question_mappings.get(question_no, '').upper() if question_no else ' - Complete Overview'}\n\n"
        f"**IMO:** {imo}\n"
        f"**Questions Fetched:** {', '.join(str(q) for q in questions_to_fetch)}\n\n"
    )

    all_artifacts = []

    if len(questions_to_fetch) == 1:
        q_no = questions_to_fetch[0]
        desc = question_mappings.get(q_no, f"Question {q_no}")
        result = await fetch_qa_details_and_create_response(
            imo, q_no, f"{tool_name_prefix}_q{q_no}", qa_db_name, qa_mongo_uri
        )
        content_text = result[0]["text"] if result else "No data available"
        summary_text += f"**Question Number:** {q_no}\n**Description:** {desc}\n\n"
        summary_text += f"## Question {q_no}\n\n{content_text}"
        if len(result) > 1:
            all_artifacts.append(result[1])
    else:
        tasks = []
        for q_no in questions_to_fetch:
            tasks.append(
                fetch_qa_details_and_create_response(
                    imo, q_no, f"{tool_name_prefix}_q{q_no}", qa_db_name, qa_mongo_uri
                )
            )
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for i, result in enumerate(results):
            q_no = questions_to_fetch[i]
            desc = question_mappings.get(q_no, f"Question {q_no}")
            if isinstance(result, BaseException):
                summary_text += f"## Question {q_no} - {desc}\n\n*Error fetching data*\n\n"
            else:
                content_text = result[0]["text"] if result else ""
                summary_text += f"## Question {q_no} - {desc}\n\n{content_text}\n\n"
                if len(result) > 1:
                    all_artifacts.append(result[1])

    return json.dumps({"summary": summary_text, "artifacts": all_artifacts}, indent=2)
