
import os
import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE")
spreadsheet_id = os.getenv("GOOGLE_SHEET_ID")

if not credentials_file or not spreadsheet_id:
    raise ValueError("Google Sheets configuration is missing in .env")

credentials = Credentials.from_service_account_file(
    credentials_file,
    scopes=SCOPES
)

client = gspread.authorize(credentials)

spreadsheet = client.open_by_key(spreadsheet_id)

print("Connected to Google Sheets successfully!")
print("Spreadsheet:", spreadsheet.title)

print("Available worksheets:")
for worksheet in spreadsheet.worksheets():
    print("-", worksheet.title)
