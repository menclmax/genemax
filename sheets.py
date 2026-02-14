"""Google Sheets integration for saving carousel posts."""

from datetime import datetime
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials

from config import GOOGLE_CREDENTIALS_PATH, GOOGLE_SHEET_NAME

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def _get_client():
    creds_path = Path(GOOGLE_CREDENTIALS_PATH)
    if not creds_path.exists():
        raise FileNotFoundError(
            f"Credentials file not found: {creds_path}\n"
            "1. Create a service account at https://console.cloud.google.com/iam-admin/serviceaccounts\n"
            "2. Download the JSON key\n"
            "3. Save it as credentials.json in the project folder\n"
            "4. Share your Google Sheet with the service account email"
        )
    creds = Credentials.from_service_account_file(str(creds_path), scopes=SCOPES)
    return gspread.authorize(creds)


def ensure_sheet_ready(ws):
    """Ensure header row exists with correct columns."""
    row1 = ws.row_values(1)
    if not row1 or row1[0] != "Date":
        headers = [
            "Date",
            "Topic",
            "Hook",
            "Slide_2",
            "Slide_3",
            "Slide_4",
            "Slide_5",
            "Slide_6",
            "Slide_7",
            "Slide_8",
            "Slide_9",
            "CTA",
        ]
        ws.update("A1:L1", [headers])


def append_carousel(carousel: dict) -> bool:
    """
    Append a carousel post to the Google Sheet.
    carousel: {topic, hook, content_slides, cta}
    Returns True on success.
    """
    gc = _get_client()
    try:
        sheet = gc.open(GOOGLE_SHEET_NAME).sheet1
    except gspread.exceptions.SpreadsheetNotFound:
        raise FileNotFoundError(
            f"Google Sheet '{GOOGLE_SHEET_NAME}' not found. "
            "Create it and share it with your service account email."
        )

    ensure_sheet_ready(sheet)

    content = carousel.get("content_slides", [])
    slides = [content[i] if i < len(content) else "" for i in range(9)]

    row = [
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        carousel.get("topic", ""),
        carousel.get("hook", ""),
        *slides,
        carousel.get("cta", ""),
    ]

    sheet.append_row(row)
    return True
