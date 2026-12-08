
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

_service = None
_spreadsheet_id = None


def get_sheets_connection():
    global _service, _spreadsheet_id

    if _service is not None:
        return _service, _spreadsheet_id

    credentials_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
    _spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID")

    if not credentials_path or not _spreadsheet_id:
        raise ValueError("Google Sheets configuration missing in .env")

    credentials_file = PROJECT_ROOT / credentials_path

    if not credentials_file.exists():
        raise FileNotFoundError(
            f"Credentials file not found: {credentials_file}"
        )

    credentials = Credentials.from_service_account_file(
        str(credentials_file),
        scopes=SCOPES,
    )

    _service = build(
        "sheets",
        "v4",
        credentials=credentials,
        cache_discovery=False,
    )

    return _service, _spreadsheet_id


def read_records(worksheet: str) -> list[dict[str, Any]]:
    service, spreadsheet_id = get_sheets_connection()

    response = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{worksheet}'!A:Z",
    ).execute()

    values = response.get("values", [])

    if not values:
        return []

    headers = values[0]
    records = []

    for row in values[1:]:
        padded = row + [""] * max(0, len(headers) - len(row))
        records.append(dict(zip(headers, padded)))

    return records


def append_record(worksheet: str, record: dict[str, Any]) -> None:
    service, spreadsheet_id = get_sheets_connection()

    response = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{worksheet}'!1:1",
    ).execute()

    headers = response.get("values", [[]])[0]

    if not headers:
        raise ValueError(f"No headers found in {worksheet}")

    row = [record.get(header, "") for header in headers]

    service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=f"'{worksheet}'!A:Z",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body={"values": [row]},
    ).execute()


def update_record_by_id(
    worksheet: str,
    id_column: str,
    record_id: str,
    updates: dict[str, Any],
) -> bool:
    service, spreadsheet_id = get_sheets_connection()

    response = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{worksheet}'!A:Z",
    ).execute()

    values = response.get("values", [])

    if not values:
        return False

    headers = values[0]

    if id_column not in headers:
        raise ValueError(f"Column {id_column} not found in {worksheet}")

    id_index = headers.index(id_column)

    for row_number, row in enumerate(values[1:], start=2):
        if len(row) > id_index and str(row[id_index]) == str(record_id):
            for column, value in updates.items():
                if column not in headers:
                    raise ValueError(
                        f"Column {column} not found in {worksheet}"
                    )

                column_index = headers.index(column) + 1

                service.spreadsheets().values().update(
                    spreadsheetId=spreadsheet_id,
                    range=(
                        f"'{worksheet}'!"
                        f"{column_letter(column_index)}{row_number}"
                    ),
                    valueInputOption="USER_ENTERED",
                    body={"values": [[value]]},
                ).execute()

            return True

    return False


def column_letter(number: int) -> str:
    result = ""

    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result

    return result
