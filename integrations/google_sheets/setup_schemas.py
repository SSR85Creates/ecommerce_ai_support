
import os
from pathlib import Path

from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build


# --------------------------------------------------
# Project configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


# --------------------------------------------------
# Worksheet schemas
# --------------------------------------------------

WORKSHEET_SCHEMAS = {
    "Users": [
        "user_id",
        "full_name",
        "email",
        "phone",
        "address",
        "city",
        "state",
        "pincode",
        "account_status",
        "created_at",
    ],

    "Products_Catalog": [
        "product_id",
        "product_name",
        "category",
        "description",
        "price",
        "stock_quantity",
        "substitute_product_ids",
        "availability_status",
        "active",
    ],

    "Cart_Items": [
        "cart_item_id",
        "user_id",
        "product_id",
        "quantity",
        "unit_price",
        "subtotal",
        "added_at",
    ],

    "Cart_Analytics": [
        "analytics_id",
        "user_id",
        "total_items",
        "total_quantity",
        "cart_value",
        "last_updated",
    ],

    "Orders_Master": [
        "order_id",
        "user_id",
        "order_date",
        "order_items",
        "total_amount",
        "payment_status",
        "order_status",
        "delivery_address",
    ],

    "Tracking_Data": [
        "tracking_id",
        "order_id",
        "user_id",
        "courier_name",
        "tracking_number",
        "current_status",
        "estimated_delivery",
        "last_updated",
    ],

    "Escalations_Log": [
        "escalation_id",
        "escalation_key",
        "user_id",
        "order_id",
        "customer_email",
        "issue_category",
        "complaint",
        "ticket_id",
        "timestamp",
        "status",
    ],

    "Support_Tickets": [
        "ticket_id",
        "user_id",
        "order_id",
        "issue_category",
        "customer_query",
        "resolution",
        "priority",
        "ticket_status",
        "created_at",
        "updated_at",
    ],
}


# --------------------------------------------------
# Google Sheets connection
# --------------------------------------------------

def get_google_sheets_service():
    credentials_path = os.getenv(
        "GOOGLE_SERVICE_ACCOUNT_FILE"
    )

    spreadsheet_id = os.getenv(
        "GOOGLE_SPREADSHEET_ID"
    )

    if not credentials_path or not spreadsheet_id:
        raise ValueError(
            "Google Sheets configuration is missing in .env"
        )

    credentials_file = PROJECT_ROOT / credentials_path

    if not credentials_file.exists():
        raise FileNotFoundError(
            f"Credentials file not found: {credentials_file}"
        )

    credentials = Credentials.from_service_account_file(
        str(credentials_file),
        scopes=SCOPES,
    )

    service = build(
        "sheets",
        "v4",
        credentials=credentials,
    )

    return service, spreadsheet_id


# --------------------------------------------------
# Schema setup
# --------------------------------------------------

def setup_schemas():
    service, spreadsheet_id = get_google_sheets_service()
    sheets_api = service.spreadsheets()

    # Verify that all required worksheets exist
    spreadsheet = sheets_api.get(
        spreadsheetId=spreadsheet_id
    ).execute()

    existing_sheets = {
        sheet["properties"]["title"]
        for sheet in spreadsheet.get("sheets", [])
    }

    missing_sheets = [
        name
        for name in WORKSHEET_SCHEMAS
        if name not in existing_sheets
    ]

    if missing_sheets:
        raise RuntimeError(
            f"Missing worksheets: {missing_sheets}. "
            "Create them before running this script."
        )

    # Check every worksheet before writing anything
    print("Checking worksheet contents...")

    for sheet_name in WORKSHEET_SCHEMAS:
        result = sheets_api.values().get(
            spreadsheetId=spreadsheet_id,
            range=f"'{sheet_name}'!A:Z",
        ).execute()

        existing_values = result.get("values", [])

        if existing_values:
            raise RuntimeError(
                f"Worksheet '{sheet_name}' is not empty. "
                "No headers were written. "
                "Please review the existing data first."
            )

    # Prepare header-writing requests
    data = []

    for sheet_name, headers in WORKSHEET_SCHEMAS.items():
        data.append({
            "range": f"'{sheet_name}'!A1",
            "values": [headers],
        })

    # Write all headers in one API request
    sheets_api.values().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={
            "valueInputOption": "RAW",
            "data": data,
        },
    ).execute()

    print("\nWorksheet schemas created successfully!")

    # Verify the written headers
    print("\nVerified worksheet headers:")

    for sheet_name, headers in WORKSHEET_SCHEMAS.items():
        result = sheets_api.values().get(
            spreadsheetId=spreadsheet_id,
            range=f"'{sheet_name}'!1:1",
        ).execute()

        saved_headers = result.get("values", [[]])[0]

        if saved_headers != headers:
            raise RuntimeError(
                f"Header verification failed for {sheet_name}"
            )

        print(
            f"- {sheet_name}: {len(saved_headers)} columns"
        )

    print(
        f"\nTotal worksheets configured: "
        f"{len(WORKSHEET_SCHEMAS)}"
    )


# --------------------------------------------------
# Main execution
# --------------------------------------------------

if __name__ == "__main__":
    try:
        setup_schemas()

    except Exception as error:
        print(f"\nSchema setup failed: {error}")
        raise
