"""
Purchase MCP Server (Python / FastMCP)

Purchase requisitions, budgets, and expense management server
for maritime vessel fleet operations.
"""

import logging
from typing import Optional

from mcp.server.fastmcp import FastMCP

from .config import config

# ---------------------------------------------------------------------------
# Logging (stderr so stdout stays clean for JSON-RPC)
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("purchase-mcp-server")

# ---------------------------------------------------------------------------
# FastMCP server
# ---------------------------------------------------------------------------
mcp = FastMCP("purchase-mcp-server", host="0.0.0.0", stateless_http=True)


# ============================================================================
# TYPESENSE UNIVERSAL SEARCH TOOLS (3)
# ============================================================================

@mcp.tool()
async def universal_purchase_search(
    query_by: str = "",
    q: str = "*",
    filter_by: str = "",
    sort_by: str = "relevance",
    page: int = 1,
    per_page: int = 50,
) -> str:
    """Query the purchase database using structured parameters to retrieve and analyze purchase requisition and purchase order data from Typesense.

    Parameters:
        query_by: Comma-separated field names for full-text search (e.g. "vesselName,prDescription,vendorOrSupplierName").
        q: Search query string (default "*"). Example: "engine parts".
        filter_by: Typesense filter syntax. Use yyyy-mm-dd for date fields (date, purchaseRequisitionDate, purchaseOrderIssuedDate, orderReadinessDate).
        sort_by: Sort field with direction (e.g. "purchaseRequisitionDate:desc"). Default "relevance".
        page: Page number (default 1).
        per_page: Results per page, max 250 (default 50).
    """
    from .tools.universal_search import purchase_search
    return await purchase_search(query_by, q, filter_by, sort_by, page, per_page)


@mcp.tool()
async def universal_budget_search(
    query_by: str = "",
    q: str = "*",
    filter_by: str = "",
    sort_by: str = "relevance",
    page: int = 1,
    per_page: int = 50,
) -> str:
    """Query the budget database using structured parameters to retrieve and analyze vessel budget and expense data from Typesense.

    Parameters:
        query_by: Comma-separated field names for full-text search (e.g. "vesselName,category").
        q: Search query string (default "*"). Example: "crew wages".
        filter_by: Typesense filter syntax. Use yyyy-mm-dd for date field.
        sort_by: Sort field with direction (e.g. "budgetAmount:desc"). Default "relevance".
        page: Page number (default 1).
        per_page: Results per page, max 250 (default 50).
    """
    from .tools.universal_search import budget_search
    return await budget_search(query_by, q, filter_by, sort_by, page, per_page)


@mcp.tool()
async def universal_expense_search(
    query_by: str = "",
    q: str = "*",
    filter_by: str = "",
    sort_by: str = "relevance",
    page: int = 1,
    per_page: int = 50,
) -> str:
    """Query the expense database using structured parameters to retrieve and analyze vessel expense and cost tracking data from Typesense.

    Parameters:
        query_by: Comma-separated field names for full-text search (e.g. "vesselName,accountDescription,vendor").
        q: Search query string (default "*"). Example: "maintenance repairs".
        filter_by: Typesense filter syntax. Use yyyy-mm-dd for expenseDate.
        sort_by: Sort field with direction (e.g. "expenseDate:desc"). Default "relevance".
        page: Page number (default 1).
        per_page: Results per page, max 250 (default 50).
    """
    from .tools.universal_search import expense_search
    return await expense_search(query_by, q, filter_by, sort_by, page, per_page)


# ============================================================================
# VESSEL EXPORT TOOLS (3)
# ============================================================================

@mcp.tool()
async def get_complete_vessel_purchase_requisition_data(
    imo: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> str:
    """Export ALL purchase requisitions for a vessel from the purchase typesense collection.

    Retrieves the complete dataset for comprehensive analysis, reporting, or bulk data processing.

    Parameters:
        imo: IMO number of the vessel (required).
        start_date: Optional start date (YYYY-MM-DD). Filters by purchaseRequisitionDate.
        end_date: Optional end date (YYYY-MM-DD). Filters by purchaseRequisitionDate.
    """
    from .tools.export_tools import vessel_purchase_export
    return await vessel_purchase_export(imo, start_date, end_date)


@mcp.tool()
async def get_complete_vessel_budget_data(
    imo: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> str:
    """Export ALL budget records for a vessel from the budget typesense collection.

    Retrieves the complete dataset for comprehensive financial planning, budget variance analysis, or bulk data processing.

    Parameters:
        imo: IMO number of the vessel (required).
        start_date: Optional start date (YYYY-MM-DD). Filters by date field.
        end_date: Optional end date (YYYY-MM-DD). Filters by date field.
    """
    from .tools.export_tools import vessel_budget_export
    return await vessel_budget_export(imo, start_date, end_date)


@mcp.tool()
async def get_complete_vessel_expense_data(
    imo: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> str:
    """Export ALL expense records for a vessel from the expense typesense collection.

    Retrieves the complete dataset for comprehensive financial analysis, audit reporting, or bulk data processing.

    Parameters:
        imo: IMO number of the vessel (required).
        start_date: Optional start date (YYYY-MM-DD). Filters by expenseDate.
        end_date: Optional end date (YYYY-MM-DD). Filters by expenseDate.
    """
    from .tools.export_tools import vessel_expense_export
    return await vessel_expense_export(imo, start_date, end_date)


# ============================================================================
# FLEET EXPORT TOOLS (3)
# ============================================================================

@mcp.tool()
async def get_complete_fleet_purchases(
    fleet_imo: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> str:
    """Export ALL purchase records for an entire fleet in JSON format.

    Steps: 1) Gets vessel IMO list from fleet, 2) Exports all purchase data via Typesense, 3) Returns JSON.

    Parameters:
        fleet_imo: IMO number of the fleet or group (required).
        start_date: Optional start date (YYYY-MM-DD).
        end_date: Optional end date (YYYY-MM-DD).
    """
    from .tools.export_tools import fleet_purchase_export
    return await fleet_purchase_export(fleet_imo, start_date, end_date)


@mcp.tool()
async def get_complete_fleet_budgets(
    fleet_imo: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> str:
    """Export ALL budget records for an entire fleet in JSON format.

    Steps: 1) Gets vessel IMO list from fleet, 2) Exports all budget data via Typesense, 3) Returns JSON.

    Parameters:
        fleet_imo: IMO number of the fleet or group (required).
        start_date: Optional start date (YYYY-MM-DD).
        end_date: Optional end date (YYYY-MM-DD).
    """
    from .tools.export_tools import fleet_budget_export
    return await fleet_budget_export(fleet_imo, start_date, end_date)


@mcp.tool()
async def get_complete_fleet_expenses(
    fleet_imo: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> str:
    """Export ALL expense records for an entire fleet in JSON format.

    Steps: 1) Gets vessel IMO list from fleet, 2) Exports all expense data via Typesense, 3) Returns JSON.

    Parameters:
        fleet_imo: IMO number of the fleet or group (required).
        start_date: Optional start date (YYYY-MM-DD).
        end_date: Optional end date (YYYY-MM-DD).
    """
    from .tools.export_tools import fleet_expense_export
    return await fleet_expense_export(fleet_imo, start_date, end_date)


# ============================================================================
# MONGODB CURATED TOOLS (3)
# ============================================================================

@mcp.tool()
async def fleet_procurement_and_budget_information(
    imo: str,
    question_no: int,
) -> str:
    """Retrieves fleet management information including fleet purchase logs, purchase activities, and budget overviews.

    Parameters:
        imo: Fleet IMO number or identifier (required).
        question_no: Information type (required). Allowed values:
            11 = Fleet Budget Overviews,
            121 = Fleet Purchase Activities,
            257 = Fleet Purchase Log Table
    """
    from .tools.mongofetch_tools import fleet_procurement_handler
    return await fleet_procurement_handler(imo, question_no)


@mcp.tool()
async def get_vessel_purchase_order_information(
    imo: str,
    question_no: int,
) -> str:
    """Retrieves vessel purchase order information including POs with forwarders and overdue PO tracking.

    Parameters:
        imo: Vessel IMO number (required).
        question_no: Information type (required). Allowed values:
            122 = Purchase Orders with Forwarders,
            123 = Purchase Orders Open More Than 180 Days
    """
    from .tools.mongofetch_tools import vessel_purchase_order_handler
    return await vessel_purchase_order_handler(imo, question_no)


@mcp.tool()
async def get_vessel_budget_expense_information(
    imo: str,
    question_no: int,
) -> str:
    """Retrieves vessel budget and expense information including OPEX variance, committed costs, and manager's statements.

    Parameters:
        imo: Vessel IMO number (required).
        question_no: Information type (required). Allowed values:
            9 = Monthly OPEX Budget Variance Analysis,
            12 = Current Year Committed Cost,
            13 = Current Year OPEX Budget and Expenditure,
            14 = Manager's Statement Current Year,
            15 = Manager's Statement Previous Year,
            16 = Previous Year OPEX Budget and Expenditure,
            17 = Budget Status Summary YTD
    """
    from .tools.mongofetch_tools import vessel_budget_expense_handler
    return await vessel_budget_expense_handler(imo, question_no)
