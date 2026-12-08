
import os
from pathlib import Path

from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

WORKSHEETS = [
    "Users",
    "Products_Catalog",
    "Cart_Items",
    "Cart_Analytics",
    "Orders_Master",
    "Tracking_Data",
    "Escalations_Log",
    "Support_Tickets",
]

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def main():
    credentials_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
    spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID")

    if not credentials_path or not spreadsheet_id:
        raise ValueError("Google Sheets settings are missing in .env")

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

    spreadsheet_api = service.spreadsheets()

    # Read current spreadsheet structure
    spreadsheet = spreadsheet_api.get(
        spreadsheetId=spreadsheet_id
    ).execute()

    existing_sheets = {
        sheet["properties"]["title"]: sheet["properties"]["sheetId"]
        for sheet in spreadsheet.get("sheets", [])
    }

    # Protect existing data in the default worksheet
    if "Sheet1" in existing_sheets:
        values = spreadsheet_api.values().get(
            spreadsheetId=spreadsheet_id,
            range="'Sheet1'!A:Z",
        ).execute().get("values", [])

        if values:
            raise RuntimeError(
                "Sheet1 contains data. No worksheets were changed. "
                "Please review it before proceeding."
            )

    # Identify worksheets that need to be created
    missing_sheets = [
        name for name in WORKSHEETS
        if name not in existing_sheets
    ]

    requests = []

    for name in missing_sheets:
        requests.append({
            "addSheet": {
                "properties": {
                    "title": name,
                    "gridProperties": {
                        "rowCount": 1000,
                        "columnCount": 26,
                    },
                }
            }
        })

    # Remove Sheet1 only after confirming it is empty
    if "Sheet1" in existing_sheets:
        requests.append({
            "deleteSheet": {
                "sheetId": existing_sheets["Sheet1"]
            }
        })

    if requests:
        spreadsheet_api.batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={"requests": requests},
        ).execute()

    # Verify final worksheet structure
    final_spreadsheet = spreadsheet_api.get(
        spreadsheetId=spreadsheet_id
    ).execute()

    print("\nGoogle Sheets worksheet setup successful!")
    print(
        "Spreadsheet:",
        final_spreadsheet["properties"]["title"],
    )

    print("\nFinal worksheets:")

    for index, sheet in enumerate(
        final_spreadsheet.get("sheets", []), start=1
    ):
        print(f"{index}. {sheet['properties']['title']}")

    print(
        f"\nTotal worksheets: "
        f"{len(final_spreadsheet.get('sheets', []))}"
    )


if __name__ == "__main__":
    main()
