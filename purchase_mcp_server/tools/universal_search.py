"""Universal search tool handlers for purchase, budget, and expense collections."""

import logging
from typing import Any

from ..company_filtering import company_filter
from ..db import typesense_search
from ..helpers import (
    convert_dates_in_filter,
    process_typesense_results,
)

logger = logging.getLogger("purchase-mcp-server")

# ---------------------------------------------------------------------------
# Include/exclude field definitions per collection
# ---------------------------------------------------------------------------

PURCHASE_INCLUDE_FIELDS = (
    "imo,vesselName,purchaseRequisitionDate,prDescription,"
    "purchaseRequisitionStatus,poValue,purchaseOrderIssuedDate,vendorOrSupplierName,"
    "accountCode,invoiceStatus,invoiceValue,prStatusColor,orderReadinessDate,"
    "orderReadinessColor,purchaseRequisitionNumber,purchaseRequisitionLink,"
    "purchaseOrderNumber,purchaseOrderLink,prType,prTypeColor,invoiceStatusColor,"
    "scanID,scanIDLink,orderPriority,currencyCode,purchaseOrderStatus,poCreatedBy,"
    "orderType,invoiceAmount,invoiceApproverName,qtcNo,qtcLink,forwarderName,"
    "forwarderRemarks,warehouseLocation,cargoType,weight,purchaseOrderAmount,"
    "purchaseRequisitionType,directPo,poInvoiceDiscrepency,purchaseRequisitionSummary,"
    "poStatusColor,purchaseOrderStage,purchaseRequisitionDescription,"
    "isNewPurchaseRequisition,isPurchaseRequisitionNotOrdered,"
    "isPurchaseRequisitionSupplied,isPurchaseOrderReady,purchaseOverviewUpdate"
)

PURCHASE_EXCLUDE_FIELDS = "embedding,vesselId,docId,fleetManagerId,technicalSuperintendentId,ownerId"

BUDGET_INCLUDE_FIELDS = "imo,vesselName,category,group,period,budgetAmount,expenseAmount,date"
BUDGET_EXCLUDE_FIELDS = "embedding"

EXPENSE_INCLUDE_FIELDS = "imo,vesselName,group,category,accountNo,accountDescription,vendor,expenseDate,expenseAmount,poAmount,expenseCategory"
EXPENSE_EXCLUDE_FIELDS = "embedding"

PURCHASE_DATE_FIELDS = ["date", "purchaseRequisitionDate", "purchaseOrderIssuedDate", "orderReadinessDate"]
BUDGET_DATE_FIELDS = ["date"]
EXPENSE_DATE_FIELDS = ["expenseDate", "poDate"]


# ---------------------------------------------------------------------------
# Generic search helper
# ---------------------------------------------------------------------------

async def _universal_search(
    collection: str,
    query_by: str,
    q: str,
    filter_by: str,
    sort_by: str,
    page: int,
    per_page: int,
    date_fields: list[str],
    include_fields: str,
    exclude_fields: str,
    default_query_by: str = "vesselName",
    record_type: str = "records",
) -> str:
    query_text = (q or "").strip() or "*"

    # Validate query_by when q is specified
    if q and q.strip() != "*" and not query_by:
        return f"query_by parameter is required when using full-text search with q parameter."

    # Convert date strings to unix timestamps in filter_by
    filter_by_converted = filter_by
    if filter_by_converted:
        filter_by_converted = convert_dates_in_filter(filter_by_converted, date_fields)

    # Apply company IMO restrictions
    filter_by_converted = await company_filter.update_typesense_filter_with_company_imos(filter_by_converted or "")

    query: dict[str, Any] = {
        "q": query_text,
        "query_by": query_by or default_query_by,
        "include_fields": include_fields,
        "exclude_fields": exclude_fields,
        "page": page,
        "per_page": min(per_page, 250),
    }

    if filter_by_converted:
        query["filter_by"] = filter_by_converted

    if sort_by and sort_by != "relevance":
        query["sort_by"] = sort_by

    try:
        results = await typesense_search(collection, query)
    except Exception as e:
        logger.error("Error performing %s search: %s", collection, e)
        return f"Error performing search: {e}"

    if not results or not results.get("hits"):
        return f"No {record_type} found for the specified criteria."

    # Post-filter: validate IMOs
    filtered_hits = []
    for hit in results.get("hits", []):
        doc = hit.get("document", {})
        imo_val = doc.get("imo")
        if imo_val is not None:
            is_valid = await company_filter.is_valid_imo_for_company(str(imo_val))
            if is_valid:
                filtered_hits.append(hit)
        else:
            filtered_hits.append(hit)

    if not filtered_hits:
        return f"No {record_type} found after filtering by company IMOs."

    results["hits"] = filtered_hits
    results["found"] = len(filtered_hits)

    return await process_typesense_results(results, f"universal_{collection}_search")


# ---------------------------------------------------------------------------
# Public handlers
# ---------------------------------------------------------------------------

async def purchase_search(
    query_by: str, q: str, filter_by: str, sort_by: str, page: int, per_page: int
) -> str:
    return await _universal_search(
        collection="purchase",
        query_by=query_by,
        q=q,
        filter_by=filter_by,
        sort_by=sort_by,
        page=page,
        per_page=per_page,
        date_fields=PURCHASE_DATE_FIELDS,
        include_fields=PURCHASE_INCLUDE_FIELDS,
        exclude_fields=PURCHASE_EXCLUDE_FIELDS,
        record_type="purchase records",
    )


async def budget_search(
    query_by: str, q: str, filter_by: str, sort_by: str, page: int, per_page: int
) -> str:
    return await _universal_search(
        collection="budget",
        query_by=query_by,
        q=q,
        filter_by=filter_by,
        sort_by=sort_by,
        page=page,
        per_page=per_page,
        date_fields=BUDGET_DATE_FIELDS,
        include_fields=BUDGET_INCLUDE_FIELDS,
        exclude_fields=BUDGET_EXCLUDE_FIELDS,
        record_type="budget records",
    )


async def expense_search(
    query_by: str, q: str, filter_by: str, sort_by: str, page: int, per_page: int
) -> str:
    return await _universal_search(
        collection="expense",
        query_by=query_by,
        q=q,
        filter_by=filter_by,
        sort_by=sort_by,
        page=page,
        per_page=per_page,
        date_fields=EXPENSE_DATE_FIELDS,
        include_fields=EXPENSE_INCLUDE_FIELDS,
        exclude_fields=EXPENSE_EXCLUDE_FIELDS,
        record_type="expense records",
    )
