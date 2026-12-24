import csv
import io
from pathlib import Path
from typing import Any

REQUIRED_FIELDS=("customer_name", "subject", "body")

class ImportValidationError(ValueError):
    """Ticket file is not of the correct format or missing required fields."""


def parse_tickets_bytes(content: bytes, filename: str) -> list[dict[str, Any]]:
    lower_name=filename.lower()
    if lower_name.endswith(".csv"):
        return _parse_csv_text(content.decode("utf-8-sig"))

    raise ImportValidationError("Unsupported file type. Upload a .csv file.")


def parse_tickets_file(path: str | Path) -> list[dict[str, Any]]:
    file_path=Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Ticket file not found: {file_path}")
    
    return parse_tickets_bytes(file_path.read_bytes(), file_path.name)


def _parse_csv_text(text: str) -> list[dict[str, Any]]:
    reader=csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ImportValidationError("CSV file is empty or missing a header row.")
    
    #Handles trailing char and uppercase/lowercase problems in input
    cleaned_headers={}
    for header in reader.fieldnames:
        if header:
            cleaned_headers[header.strip().lower()]=header

    for req in REQUIRED_FIELDS:
        if req not in cleaned_headers:
            raise ImportValidationError(f"CSV is missing required column: '{req}'.")

    cust_key=cleaned_headers["customer_name"]
    subj_key=cleaned_headers["subject"]
    body_key=cleaned_headers["body"]
    
    #Create tickets 
    tickets=[]
    for row_num, raw_row in enumerate(reader, start=2):
        customer_name=(raw_row.get(cust_key) or "").strip()
        subject=(raw_row.get(subj_key) or "").strip()
        body=(raw_row.get(body_key) or "").strip()

        if not customer_name:
            raise ImportValidationError(
                f"Row {row_num} is missing customer_name."
            )
        if not subject:
                raise ImportValidationError(
                    f"Row {row_num} is missing subject."
                )
        if not body:
                raise ImportValidationError(
                    f"Row {row_num} is missing body."
                )

        tickets.append(
            {
                "customer_name":customer_name,
                "subject":subject,
                "body":body,
            }
        )

    if not tickets:#Empty
        raise ImportValidationError("No valid ticket rows found in CSV.")
    return tickets


