"""Export tool handlers for vessel and fleet purchase/budget/expense data."""

import json
import logging
from datetime import datetime, timezone
from typing import Optional

from ..company_filtering import company_filter
from ..db import typesense_export
from ..helpers import (
    convert_unix_dates,
    export_data_for_imo_list_generic,
    get_vessel_imo_list_from_fleet,
)

logger = logging.getLogger("purchase-mcp-server")


# ---------------------------------------------------------------------------
# Generic single-vessel export helper
# ---------------------------------------------------------------------------

async def _vessel_export(
    collection: str,
    imo: str,
    date_field: str,
    start_date: Optional[str],
    end_date: Optional[str],
    exclude_fields: str,
    export_type: str,
    record_label: str,
) -> str:
    if not imo:
        return "IMO number is required."

    # Validate vessel IMO
    is_valid = await company_filter.is_valid_imo_for_company(imo)
    if not is_valid:
        return f"Access denied: Vessel IMO {imo} does not belong to your company."

    def _date_to_ts(date_str: str) -> int:
        return int(datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())

    filter_parts: list[str] = [f"imo:{imo}"]
    if start_date:
        filter_parts.append(f"{date_field}:>={_date_to_ts(start_date)}")
    if end_date:
        filter_parts.append(f"{date_field}:<={_date_to_ts(end_date)}")

    filter_by = " && ".join(filter_parts)

    try:
        export_result = await typesense_export(collection, {
            "filter_by": filter_by,
            "exclude_fields": exclude_fields,
        })

        if isinstance(export_result, bytes):
            export_result = export_result.decode("utf-8")
        export_str = str(export_result)

        documents = []
        for line in export_str.split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                doc = json.loads(line)
                doc.pop("embedding", None)
                doc = convert_unix_dates(doc)
                documents.append(doc)
            except Exception:
                pass

        if not documents:
            return f"No {record_label} found for vessel with IMO {imo}."

        vessel_name = documents[0].get("vesselName")
        return json.dumps({
            "summary": {
                "imo": imo,
                "vesselName": vessel_name,
                "recordCount": len(documents),
                "exportType": export_type,
            },
            "data": documents,
        }, indent=2)

    except Exception as e:
        logger.error("Error exporting %s for IMO %s: %s", record_label, imo, e)
        return f"Error exporting {record_label}: {e}"


# ---------------------------------------------------------------------------
# Generic fleet export helper
# ---------------------------------------------------------------------------

async def _fleet_export(
    fleet_imo: int,
    collection: str,
    date_field: str,
    start_date: Optional[str],
    end_date: Optional[str],
    exclude_fields: str,
    timestamp_fields: list[str],
    export_type: str,
    record_label: str,
) -> str:
    if not fleet_imo:
        return f"fleet_imo is required."

    # Validate fleet IMO
    is_valid = await company_filter.is_valid_imo_for_company(str(fleet_imo))
    if not is_valid:
        return f"Access denied: Fleet IMO {fleet_imo} does not belong to your company."

    # Get vessel IMO list from fleet
    vessel_imo_list = await get_vessel_imo_list_from_fleet(fleet_imo)
    if not vessel_imo_list:
        return f"No vessels found for fleet IMO: {fleet_imo}"

    # Filter by company
    filtered_imo_list = await company_filter.filter_imo_list_for_company(vessel_imo_list)
    if not filtered_imo_list:
        return f"No vessels found for fleet IMO {fleet_imo} that belong to your company."

    # Export data for all vessels
    documents = await export_data_for_imo_list_generic(
        collection_name=collection,
        imo_list=filtered_imo_list,
        start_date=start_date,
        end_date=end_date,
        date_field=date_field,
        exclude_fields=exclude_fields,
        timestamp_fields=timestamp_fields,
    )

    if not documents:
        return f"No {record_label} found for fleet IMO {fleet_imo} with the specified criteria."

    # Process documents
    processed = []
    for doc in documents:
        doc.pop("embedding", None)
        processed.append(convert_unix_dates(doc))

    fleet_name = documents[0].get("fleetName") if documents else None

    return json.dumps({
        "summary": {
            "fleetImo": fleet_imo,
            "fleetName": fleet_name,
            "recordCount": len(processed),
            "exportType": export_type,
            "vesselCount": len(vessel_imo_list),
        },
        "data": processed,
    }, indent=2)


# ---------------------------------------------------------------------------
# Vessel export handlers
# ---------------------------------------------------------------------------

async def vessel_purchase_export(
    imo: str, start_date: Optional[str] = None, end_date: Optional[str] = None
) -> str:
    return await _vessel_export(
        collection="purchase",
        imo=imo,
        date_field="purchaseRequisitionDate",
        start_date=start_date,
        end_date=end_date,
        exclude_fields="embedding",
        export_type="purchase_requisition_data",
        record_label="purchase requisitions",
    )


async def vessel_budget_export(
    imo: str, start_date: Optional[str] = None, end_date: Optional[str] = None
) -> str:
    return await _vessel_export(
        collection="budget",
        imo=imo,
        date_field="date",
        start_date=start_date,
        end_date=end_date,
        exclude_fields="_id,docId,fleetId,vesselId,fleetManagerId,technicalSuperintendentId",
        export_type="complete_budget_data",
        record_label="budget records",
    )


async def vessel_expense_export(
    imo: str, start_date: Optional[str] = None, end_date: Optional[str] = None
) -> str:
    return await _vessel_export(
        collection="expense",
        imo=imo,
        date_field="expenseDate",
        start_date=start_date,
        end_date=end_date,
        exclude_fields="_id,docId,fleetId,vesselId,fleetManagerId,technicalSuperintendentId",
        export_type="complete_expense_data",
        record_label="expense records",
    )


# ---------------------------------------------------------------------------
# Fleet export handlers
# ---------------------------------------------------------------------------

async def fleet_purchase_export(
    fleet_imo: int, start_date: Optional[str] = None, end_date: Optional[str] = None
) -> str:
    return await _fleet_export(
        fleet_imo=fleet_imo,
        collection="purchase",
        date_field="purchaseRequisitionDate",
        start_date=start_date,
        end_date=end_date,
        exclude_fields="embedding",
        timestamp_fields=["purchaseRequisitionDate", "purchaseOrderIssuedDate", "orderReadinessDate"],
        export_type="fleet_purchase_data",
        record_label="purchase records",
    )


async def fleet_budget_export(
    fleet_imo: int, start_date: Optional[str] = None, end_date: Optional[str] = None
) -> str:
    return await _fleet_export(
        fleet_imo=fleet_imo,
        collection="budget",
        date_field="date",
        start_date=start_date,
        end_date=end_date,
        exclude_fields="embedding",
        timestamp_fields=["date"],
        export_type="fleet_budget_data",
        record_label="budget records",
    )


async def fleet_expense_export(
    fleet_imo: int, start_date: Optional[str] = None, end_date: Optional[str] = None
) -> str:
    return await _fleet_export(
        fleet_imo=fleet_imo,
        collection="expense",
        date_field="expenseDate",
        start_date=start_date,
        end_date=end_date,
        exclude_fields="embedding,vesselId,fleetId,docId,fleetManagerId,technicalSuperintendentId,ownerId",
        timestamp_fields=["expenseDate", "poDate"],
        export_type="fleet_expense_data",
        record_label="expense records",
    )
