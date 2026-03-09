"""MongoDB curated data tool handlers for purchase/budget/expense QA data."""

import logging

from ..company_filtering import company_filter
from ..helpers import fetch_qa_details_and_create_response

logger = logging.getLogger("purchase-mcp-server")


async def fleet_procurement_handler(imo: str, question_no: int) -> str:
    """Handler for fleet_procurement_and_budget_information tool."""
    if not imo:
        return "IMO is required."
    if not question_no:
        return "Question number is required."

    # Validate fleet IMO
    is_valid = await company_filter.is_valid_imo_for_company(imo)
    if not is_valid:
        return f"Access denied: Fleet IMO {imo} does not belong to your company."

    allowed = [11, 121, 257]
    if question_no not in allowed:
        return f"Invalid question number: {question_no}. Allowed values are: {', '.join(str(q) for q in allowed)}"

    try:
        result = await fetch_qa_details_and_create_response(
            imo, question_no, f"fleet_procurement_and_budget_information_q{question_no}"
        )
        text_parts = [item.get("text", "") for item in result if item.get("text")]
        return "\n\n".join(text_parts) if text_parts else "No data available"
    except Exception as e:
        logger.error("Error in fleet_procurement_handler: %s", e)
        return f"Error retrieving fleet management information: {e}"


async def vessel_purchase_order_handler(imo: str, question_no: int) -> str:
    """Handler for get_vessel_purchase_order_information tool."""
    if not imo:
        return "IMO is required."
    if not question_no:
        return "Question number is required."

    # Validate vessel IMO
    is_valid = await company_filter.is_valid_imo_for_company(imo)
    if not is_valid:
        return f"Access denied: Vessel IMO {imo} does not belong to your company."

    allowed = [122, 123]
    if question_no not in allowed:
        return f"Invalid question number: {question_no}. Allowed values are: {', '.join(str(q) for q in allowed)}"

    try:
        result = await fetch_qa_details_and_create_response(
            imo, question_no, f"get_vessel_purchase_order_information_q{question_no}"
        )
        text_parts = [item.get("text", "") for item in result if item.get("text")]
        return "\n\n".join(text_parts) if text_parts else "No data available"
    except Exception as e:
        logger.error("Error in vessel_purchase_order_handler: %s", e)
        return f"Error retrieving vessel purchase order information: {e}"


async def vessel_budget_expense_handler(imo: str, question_no: int) -> str:
    """Handler for get_vessel_budget_expense_information tool."""
    if not imo:
        return "IMO is required."
    if not question_no:
        return "Question number is required."

    # Validate vessel IMO
    is_valid = await company_filter.is_valid_imo_for_company(imo)
    if not is_valid:
        return f"Access denied: Vessel IMO {imo} does not belong to your company."

    allowed = [9, 12, 13, 14, 15, 16, 17]
    if question_no not in allowed:
        return f"Invalid question number: {question_no}. Allowed values are: {', '.join(str(q) for q in allowed)}"

    try:
        result = await fetch_qa_details_and_create_response(
            imo, question_no, f"get_vessel_budget_expense_information_q{question_no}"
        )
        text_parts = [item.get("text", "") for item in result if item.get("text")]
        return "\n\n".join(text_parts) if text_parts else "No data available"
    except Exception as e:
        logger.error("Error in vessel_budget_expense_handler: %s", e)
        return f"Error retrieving vessel budget expense information: {e}"
