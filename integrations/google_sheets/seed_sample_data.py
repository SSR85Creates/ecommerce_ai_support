
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

NOW = datetime.now(timezone.utc)

HEADERS = {
    "Users": [
        "user_id", "full_name", "email", "phone", "address",
        "city", "state", "pincode", "account_status", "created_at"
    ],
    "Products_Catalog": [
        "product_id", "product_name", "category", "description",
        "price", "stock_quantity", "substitute_product_ids",
        "availability_status", "active"
    ],
    "Cart_Items": [
        "cart_item_id", "user_id", "product_id", "quantity",
        "unit_price", "subtotal", "added_at"
    ],
    "Cart_Analytics": [
        "analytics_id", "user_id", "total_items",
        "total_quantity", "cart_value", "last_updated"
    ],
    "Orders_Master": [
        "order_id", "user_id", "order_date", "order_items",
        "total_amount", "payment_status", "order_status",
        "delivery_address"
    ],
    "Tracking_Data": [
        "tracking_id", "order_id", "user_id", "courier_name",
        "tracking_number", "current_status",
        "estimated_delivery", "last_updated"
    ],
    "Escalations_Log": [
        "escalation_id", "escalation_key", "user_id", "order_id",
        "customer_email", "issue_category", "complaint",
        "ticket_id", "timestamp", "status"
    ],
    "Support_Tickets": [
        "ticket_id", "user_id", "order_id", "issue_category",
        "customer_query", "resolution", "priority",
        "ticket_status", "created_at", "updated_at"
    ],
}


def timestamp(days_ago=0):
    return (
        NOW - timedelta(days=days_ago)
    ).isoformat(timespec="seconds")


# --------------------------------------------------
# Google Sheets connection
# --------------------------------------------------

def get_service():
    credentials_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
    spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID")

    if not credentials_path or not spreadsheet_id:
        raise ValueError("Google Sheets settings missing in .env")

    credentials_file = PROJECT_ROOT / credentials_path

    if not credentials_file.exists():
        raise FileNotFoundError(
            f"Credentials file not found: {credentials_file}"
        )

    credentials = Credentials.from_service_account_file(
        str(credentials_file),
        scopes=SCOPES,
    )

    service = build("sheets", "v4", credentials=credentials)
    return service, spreadsheet_id


# --------------------------------------------------
# Generate fictional test records
# --------------------------------------------------

def create_users():
    customers = [
        ("Aarav Sharma", "Chennai"),
        ("Priya Nair", "Bengaluru"),
        ("Rahul Mehta", "Mumbai"),
        ("Ananya Iyer", "Coimbatore"),
        ("Vikram Rao", "Hyderabad"),
        ("Sneha Patel", "Ahmedabad"),
        ("Arjun Kumar", "Pune"),
        ("Meera Das", "Kolkata"),
        ("Karthik Reddy", "Chennai"),
        ("Divya Menon", "Kochi"),
    ]

    rows = []

    for i, (name, city) in enumerate(customers, start=1):
        state = {
            "Chennai": "Tamil Nadu",
            "Coimbatore": "Tamil Nadu",
            "Bengaluru": "Karnataka",
            "Mumbai": "Maharashtra",
            "Hyderabad": "Telangana",
            "Ahmedabad": "Gujarat",
            "Pune": "Maharashtra",
            "Kolkata": "West Bengal",
            "Kochi": "Kerala",
        }[city]

        rows.append([
            f"USR{i:03d}",
            name,
            f"customer{i}@example.com",
            f"90000000{i:02d}",
            f"Test Address {i}",
            city,
            state,
            f"6000{i:04d}",
            "Active",
            timestamp(60 - i),
        ])

    return rows


def create_products():
    categories = [
        "Electronics",
        "Home Appliances",
        "Accessories",
        "Office Supplies",
        "Personal Care",
    ]

    rows = []

    for i in range(1, 201):
        category = categories[(i - 1) // 40]
        group_start = ((i - 1) // 40) * 40 + 1

        substitutes = [
            f"PRD{j:03d}"
            for j in range(group_start, group_start + 40)
            if j != i
        ][:3]

        stock = 0 if i % 17 == 0 else 5 + (i % 46)
        price = round(199 + i * 37.5, 2)

        rows.append([
            f"PRD{i:03d}",
            f"{category} Product {i:03d}",
            category,
            f"Fictional sample {category.lower()} item {i:03d}",
            price,
            stock,
            ",".join(substitutes),
            "Out of Stock" if stock == 0 else "Available",
            "TRUE",
        ])

    return rows


def create_cart_items(products):
    rows = []

    for i in range(1, 16):
        user_number = ((i - 1) % 10) + 1
        product = products[i - 1]
        quantity = (i % 3) + 1
        price = product[4]

        rows.append([
            f"CART{i:03d}",
            f"USR{user_number:03d}",
            f"PRD{i:03d}",
            quantity,
            price,
            round(quantity * price, 2),
            timestamp(i),
        ])

    return rows


def create_cart_analytics(cart_items):
    rows = []

    for i in range(1, 11):
        user_id = f"USR{i:03d}"

        customer_items = [
            item for item in cart_items if item[1] == user_id
        ]

        rows.append([
            f"ANL{i:03d}",
            user_id,
            len(customer_items),
            sum(item[3] for item in customer_items),
            round(sum(item[5] for item in customer_items), 2),
            timestamp(),
        ])

    return rows


def create_orders_and_tracking(products):
    orders = []
    tracking = []

    for i in range(1, 21):
        user_number = ((i - 1) % 10) + 1
        product = products[i - 1]
        quantity = (i % 3) + 1
        price = product[4]

        order_id = f"ORD{i:03d}"
        user_id = f"USR{user_number:03d}"

        item_summary = [{
            "product_id": f"PRD{i:03d}",
            "product_name": product[1],
            "quantity": quantity,
            "unit_price": price,
        }]

        status = (
            "Delivered" if i % 3 == 0
            else "Shipped" if i % 3 == 1
            else "Processing"
        )

        orders.append([
            order_id,
            user_id,
            timestamp(i),
            json.dumps(item_summary),
            round(quantity * price, 2),
            "Paid" if i % 5 else "Pending",
            status,
            f"Test Delivery Address {user_number}",
        ])

        tracking.append([
            f"TRK{i:03d}",
            order_id,
            user_id,
            "Sample Courier",
            f"TRACK{i:06d}",
            status,
            (NOW + timedelta(days=3 + i % 5)).date().isoformat(),
            timestamp(),
        ])

    return orders, tracking


def create_escalations():
    issues = [
        ("Delayed Delivery", "Sample order has not arrived."),
        ("Refund Request", "Sample refund has not been processed."),
        ("Damaged Product", "Sample product arrived damaged."),
    ]

    rows = []

    for i, (category, complaint) in enumerate(issues, start=1):
        rows.append([
            f"ESC{i:03d}",
            f"USR{i:03d}-ORD{i:03d}-{category.upper().replace(' ', '-')}",
            f"USR{i:03d}",
            f"ORD{i:03d}",
            f"customer{i}@example.com",
            category,
            complaint,
            f"TKT{i:03d}",
            timestamp(i),
            "Open",
        ])

    return rows


def create_support_tickets():
    categories = [
        "Product Information",
        "Order Status",
        "Shipping Query",
        "Return Request",
        "Refund Query",
        "Warranty Query",
        "Damaged Product",
        "Payment Query",
        "Delivery Delay",
        "General Support",
    ]

    rows = []

    for i, category in enumerate(categories, start=1):
        rows.append([
            f"TKT{i:03d}",
            f"USR{i:03d}",
            f"ORD{i:03d}",
            category,
            f"Fictional customer query about {category.lower()}.",
            "",
            "Medium",
            "Open",
            timestamp(i),
            timestamp(),
        ])

    return rows


# --------------------------------------------------
# Validate cross-worksheet relationships
# --------------------------------------------------

def validate_data(data):
    user_ids = {row[0] for row in data["Users"]}
    product_ids = {row[0] for row in data["Products_Catalog"]}
    order_ids = {row[0] for row in data["Orders_Master"]}

    for row in data["Cart_Items"]:
        assert row[1] in user_ids
        assert row[2] in product_ids

    for row in data["Cart_Analytics"]:
        assert row[1] in user_ids

    for row in data["Orders_Master"]:
        assert row[1] in user_ids

    for row in data["Tracking_Data"]:
        assert row[1] in order_ids
        assert row[2] in user_ids

    for row in data["Escalations_Log"]:
        assert row[2] in user_ids
        assert row[3] in order_ids

    for row in data["Support_Tickets"]:
        assert row[1] in user_ids
        if row[2]:
            assert row[2] in order_ids

    print("Sample data relationship validation successful.")


# --------------------------------------------------
# Check headers and existing records
# --------------------------------------------------

def validate_worksheets(sheets_api, spreadsheet_id):
    spreadsheet = sheets_api.get(
        spreadsheetId=spreadsheet_id
    ).execute()

    existing = {
        sheet["properties"]["title"]
        for sheet in spreadsheet.get("sheets", [])
    }

    missing = set(HEADERS) - existing

    if missing:
        raise RuntimeError(
            f"Missing worksheets: {sorted(missing)}"
        )

    print("\nChecking worksheet headers and existing records...")

    for name, expected_headers in HEADERS.items():
        result = sheets_api.values().get(
            spreadsheetId=spreadsheet_id,
            range=f"'{name}'!A1:Z",
        ).execute()

        values = result.get("values", [])

        if not values or values[0] != expected_headers:
            raise RuntimeError(
                f"Header mismatch in '{name}'. "
                "Please verify the worksheet schema."
            )

        # Ignore row 1; check only actual data rows.
        actual_records = [
            row for row in values[1:]
            if any(str(cell).strip() for cell in row)
        ]

        if actual_records:
            raise RuntimeError(
                f"Worksheet '{name}' already has "
                f"{len(actual_records)} data rows. "
                "No sample data was written."
            )

    print("All eight worksheets have correct headers and are empty below row 1.")


# --------------------------------------------------
# Insert and verify test data
# --------------------------------------------------

def main():
    service, spreadsheet_id = get_service()
    sheets_api = service.spreadsheets()

    users = create_users()
    products = create_products()
    carts = create_cart_items(products)
    analytics = create_cart_analytics(carts)
    orders, tracking = create_orders_and_tracking(products)

    data = {
        "Users": users,
        "Products_Catalog": products,
        "Cart_Items": carts,
        "Cart_Analytics": analytics,
        "Orders_Master": orders,
        "Tracking_Data": tracking,
        "Escalations_Log": create_escalations(),
        "Support_Tickets": create_support_tickets(),
    }

    validate_data(data)
    validate_worksheets(sheets_api, spreadsheet_id)

    # Prepare writes starting at row 2, preserving headers.
    updates = []

    for sheet_name, rows in data.items():
        updates.append({
            "range": f"'{sheet_name}'!A2",
            "values": rows,
        })

    sheets_api.values().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={
            "valueInputOption": "RAW",
            "data": updates,
        },
    ).execute()

    print("\nSample data inserted successfully!")
    print("\nVerifying record counts:")

    total = 0

    for sheet_name, rows in data.items():
        result = sheets_api.values().get(
            spreadsheetId=spreadsheet_id,
            range=f"'{sheet_name}'!A2:A",
        ).execute()

        actual = len(result.get("values", []))

        if actual != len(rows):
            raise RuntimeError(
                f"Count mismatch in {sheet_name}: "
                f"expected {len(rows)}, received {actual}"
            )

        total += actual
        print(f"- {sheet_name}: {actual} records")

    print(f"\nTotal sample records: {total}")
    print("All sample data checks completed successfully.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nSample data setup failed: {error}")
        raise
