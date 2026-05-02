"""Reads Google Sheets and upserts rows to PostgreSQL."""
import json
import os

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from sqlalchemy import create_engine, text

load_dotenv()

SPREADSHEET_ID = os.environ["SPREADSHEET_ID"]
DATABASE_URL = os.environ["DATABASE_URL"]

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]


def get_sheet_client() -> gspread.Client:
    raw = os.environ["GOOGLE_CREDENTIALS"]
    info = json.loads(raw)
    creds = Credentials.from_service_account_info(info, scopes=SCOPES)
    return gspread.authorize(creds)


def sync_transactions(gc: gspread.Client, engine) -> None:
    """
    Reads the 'Transactions' sheet and upserts into the transactions table.
    Expected columns: Date, Description, Amount, Category, Account
    Adjust sheet name and column mapping to match your actual spreadsheet.
    """
    ws = gc.open_by_key(SPREADSHEET_ID).worksheet("Transactions")
    rows = ws.get_all_records()

    with engine.begin() as conn:
        for i, row in enumerate(rows):
            sheet_row_id = f"transactions:{i + 2}"  # row 1 = header
            conn.execute(
                text("""
                    INSERT INTO transactions (date, description, amount, category, account, sheet_row_id)
                    VALUES (:date, :description, :amount, :category, :account, :sheet_row_id)
                    ON CONFLICT (sheet_row_id) DO UPDATE SET
                        date        = EXCLUDED.date,
                        description = EXCLUDED.description,
                        amount      = EXCLUDED.amount,
                        category    = EXCLUDED.category,
                        account     = EXCLUDED.account
                """),
                {
                    "date": row.get("Date"),
                    "description": row.get("Description"),
                    "amount": row.get("Amount"),
                    "category": row.get("Category"),
                    "account": row.get("Account"),
                    "sheet_row_id": sheet_row_id,
                },
            )
    print(f"Synced {len(rows)} transactions.")


def sync_accounts(gc: gspread.Client, engine) -> None:
    """
    Reads the 'Accounts' sheet and upserts into the accounts table.
    Expected columns: Name, Type
    Adjust to match your actual spreadsheet.
    """
    ws = gc.open_by_key(SPREADSHEET_ID).worksheet("Accounts")
    rows = ws.get_all_records()

    with engine.begin() as conn:
        for row in rows:
            conn.execute(
                text("""
                    INSERT INTO accounts (name, type)
                    VALUES (:name, :type)
                    ON CONFLICT (name) DO UPDATE SET type = EXCLUDED.type
                """),
                {"name": row.get("Name"), "type": row.get("Type")},
            )
    print(f"Synced {len(rows)} accounts.")


def main() -> None:
    gc = get_sheet_client()
    engine = create_engine(DATABASE_URL)
    sync_accounts(gc, engine)
    sync_transactions(gc, engine)
    engine.dispose()
    print("Sync complete.")


if __name__ == "__main__":
    main()
