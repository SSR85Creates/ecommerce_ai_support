
import json
import os
import uuid
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv
from crewai import Agent
from crewai.tools import tool

from integrations.google_sheets.sheets_service import (
    read_records,
    append_record,
)
from rag.retrieval.search_policies import search_policies


PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


def now():
    return datetime.now(timezone.utc).isoformat()


def normalize_category(category: str) -> str:
    """Normalize common variations of support issue categories."""
    value = (category or "").strip().lower()

    if "damag" in value or "defect" in value:
        return "damaged product"

    return value


def find_existing_ticket(user_id, order_id, issue_category):
    """Find an existing active ticket for the same customer issue."""

    records = read_records("Support_Tickets")
    requested_category = normalize_category(issue_category)

    for record in records:
        existing_category = normalize_category(
            record.get("issue_category", "")
        )
        status = record.get("ticket_status", "").strip().upper()

        if (
            record.get("user_id") == user_id
            and record.get("order_id", "") == (order_id or "")
            and existing_category == requested_category
            and status in ("OPEN", "PENDING")
        ):
            return record

    return None


def send_escalation_notification(
    user,
    ticket_id,
    order_id,
    issue_category,
    customer_query,
    resolution,
    priority,
    created_at
):
    """Send high-priority ticket details to the n8n webhook."""

    priority = (priority or "MEDIUM").strip().upper()

    if priority not in ("HIGH", "CRITICAL"):
        return {
            "notification_sent": False,
            "notification_status": "NOT_REQUIRED",
            "message": "Email escalation not required for this priority."
        }

    webhook_url = os.getenv("N8N_WEBHOOK_URL", "").strip()

    if not webhook_url:
        return {
            "notification_sent": False,
            "notification_status": "NOT_CONFIGURED",
            "message": "Ticket saved, but n8n webhook URL is not configured."
        }

    customer_email = (user.get("email") or "").strip()

    if not customer_email:
        return {
            "notification_sent": False,
            "notification_status": "MISSING_EMAIL",
            "message": "Ticket saved, but customer email is unavailable."
        }

    customer_message = (
        f"Customer query: {customer_query}\n"
        f"Recorded resolution: {resolution}"
    )

    payload = {
        "ticket_id": ticket_id,
        "customer_name": user.get("full_name", ""),
        "customer_email": customer_email,
        "order_id": order_id or "",
        "issue": issue_category,
        "priority": priority,
        "message": customer_message,
        "created_at": created_at
    }

    try:
        response = httpx.post(
            webhook_url,
            json=payload,
            timeout=15.0
        )
        response.raise_for_status()

        return {
            "notification_sent": True,
            "notification_status": "SENT_TO_N8N",
            "message": "Escalation payload accepted by the n8n webhook."
        }

    except httpx.HTTPError as exc:
        return {
            "notification_sent": False,
            "notification_status": "FAILED",
            "message": (
                "Ticket saved successfully, but the n8n notification "
                f"could not be confirmed ({type(exc).__name__})."
            )
        }


@tool("get_tracking_status")
def get_tracking_status(order_id: str, user_id: str) -> str:
    """Retrieve tracking information for a customer's order."""

    orders = read_records("Orders_Master")

    order = next(
        (
            o for o in orders
            if o.get("order_id") == order_id
            and o.get("user_id") == user_id
        ),
        None
    )

    if not order:
        return "Order not found for this customer."

    tracking_records = read_records("Tracking_Data")

    tracking = next(
        (
            t for t in tracking_records
            if t.get("order_id") == order_id
            and t.get("user_id") == user_id
        ),
        None
    )

    if not tracking:
        return json.dumps({
            "order_id": order_id,
            "order_status": order.get("order_status"),
            "tracking": "Tracking information not available yet."
        })

    return json.dumps(tracking, ensure_ascii=False)


@tool("search_policy_documents")
def search_policy_documents_tool(question: str) -> str:
    """Retrieve relevant ShopEase policy information using FAISS RAG."""

    results = search_policies(question, k=3)

    return json.dumps(results, ensure_ascii=False)


@tool("check_escalation_duplicate")
def check_escalation_duplicate(
    user_id: str,
    order_id: str,
    issue_category: str
) -> str:
    """Check existing active support tickets for duplicate complaints."""

    duplicate = find_existing_ticket(
        user_id,
        order_id,
        issue_category
    )

    if duplicate:
        return json.dumps({
            "duplicate": True,
            "existing_ticket_id": duplicate.get("ticket_id"),
            "status": duplicate.get("ticket_status")
        })

    return json.dumps({"duplicate": False})


@tool("log_support_ticket")
def log_support_ticket(
    user_id: str,
    order_id: str,
    issue_category: str,
    customer_query: str,
    resolution: str,
    priority: str = "MEDIUM"
) -> str:
    """
    Save a support ticket and notify n8n for HIGH or CRITICAL tickets.
    Duplicate tickets do not generate additional notifications.
    """

    users = read_records("Users")

    user = next(
        (
            u for u in users
            if u.get("user_id") == user_id
            and u.get("account_status", "").lower() == "active"
        ),
        None
    )

    if not user:
        return "Invalid or inactive customer."

    if order_id:
        orders = read_records("Orders_Master")

        valid_order = any(
            o.get("order_id") == order_id
            and o.get("user_id") == user_id
            for o in orders
        )

        if not valid_order:
            return "Order does not belong to this customer."

    # Mandatory duplicate check before inserting a new ticket.
    duplicate = find_existing_ticket(
        user_id,
        order_id,
        issue_category
    )

    if duplicate:
        return json.dumps({
            "success": True,
            "duplicate": True,
            "message": "An active support ticket already exists.",
            "ticket_id": duplicate.get("ticket_id"),
            "ticket_status": duplicate.get("ticket_status"),
            "notification_sent": False
        })

    ticket_id = "TKT-" + uuid.uuid4().hex[:8].upper()
    created_at = now()
    normalized_priority = (priority or "MEDIUM").strip().upper()

    append_record("Support_Tickets", {
        "ticket_id": ticket_id,
        "user_id": user_id,
        "order_id": order_id,
        "issue_category": issue_category,
        "customer_query": customer_query,
        "resolution": resolution,
        "priority": normalized_priority,
        "ticket_status": "OPEN",
        "created_at": created_at,
        "updated_at": created_at
    })

    # Notify n8n only after the new ticket has been saved.
    notification = send_escalation_notification(
        user=user,
        ticket_id=ticket_id,
        order_id=order_id,
        issue_category=issue_category,
        customer_query=customer_query,
        resolution=resolution,
        priority=normalized_priority,
        created_at=created_at
    )

    return json.dumps({
        "success": True,
        "duplicate": False,
        "ticket_id": ticket_id,
        "ticket_status": "OPEN",
        **notification
    }, ensure_ascii=False)


def create_support_escalation_agent():
    """Create the CrewAI Support and Escalation Specialist."""

    return Agent(
        role="Customer Support and Escalation Specialist",
        goal=(
            "Resolve customer support questions using policy knowledge, "
            "retrieve order tracking, record support tickets, and notify "
            "the escalation workflow for high-priority cases."
        ),
        backstory=(
            "You are an experienced ShopEase customer support specialist. "
            "Use verified tracking records and retrieved policy information. "
            "Never invent delivery dates or policy terms. "
            "Before creating a ticket, check for an existing active ticket. "
            "Never create duplicate tickets for the same customer issue. "
            "Use the ticket logging tool to record new tickets. "
            "The tool handles n8n notification for HIGH and CRITICAL tickets."
        ),
        tools=[
            get_tracking_status,
            search_policy_documents_tool,
            check_escalation_duplicate,
            log_support_ticket
        ],
        llm="openai/" + os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        verbose=True,
        allow_delegation=False
    )
