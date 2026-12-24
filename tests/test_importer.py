from pathlib import Path
import pytest
from importer import ImportValidationError, parse_tickets_bytes, parse_tickets_file


def test_parse():
    csv_bytes = (
        b"customer_name,subject,body\n"
        b'  Jordan Lee , Double charge ,"Hi, I was charged twice".  \n'
        b"Sam Patel,Login issue,Cannot reset password\n"
    )

    tickets = parse_tickets_bytes(csv_bytes, "tickets.csv")

    assert tickets == [
        {
            "customer_name": "Jordan Lee",
            "subject": "Double charge",
            "body": "Hi, I was charged twice.",
        },
        {
            "customer_name": "Sam Patel",
            "subject": "Login issue",
            "body": "Cannot reset password",
        },
    ]


def test_wrong_ext():
    with pytest.raises(ImportValidationError, match="Unsupported file type"):
        parse_tickets_bytes(b"customer_name,subject,body\n", "tickets.json")


def test_empty():
    with pytest.raises(ImportValidationError, match="empty or missing a header row"):
        parse_tickets_bytes(b"", "tickets.csv")


def test_missing_header_col() -> None:
    csv_bytes = b"customer_name,subject\n"

    with pytest.raises(ImportValidationError, match="missing required column: 'body'"):
        parse_tickets_bytes(csv_bytes, "tickets.csv")


def test_no_tickets() -> None:
    csv_bytes = b"customer_name,subject,body\n"

    with pytest.raises(ImportValidationError, match="No valid ticket rows found"):
        parse_tickets_bytes(csv_bytes, "tickets.csv")


def test_missing_name() -> None:
    csv_bytes =   csv_bytes = (
            b"customer_name,subject,body\n"
            b', Double charge ,"Hi, I was charged twice".  \n'
            b"Sam Patel,Login issue,Cannot reset password\n"
        )

    with pytest.raises(ImportValidationError, match="Row 2 is missing customer_name"):
        parse_tickets_bytes(csv_bytes, "tickets.csv")
       
        
def test_missing_subject() -> None:
    csv_bytes =   csv_bytes = (
            b"customer_name,subject,body\n"
            b'Jordan Lee, Double charge ,"Hi, I was charged twice".  \n'
            b"Sam Patel,,Cannot reset password\n"
        )

    with pytest.raises(ImportValidationError, match="Row 3 is missing subject"):
        parse_tickets_bytes(csv_bytes, "tickets.csv")
       
        
def test_missing_body() -> None:
    csv_bytes =   csv_bytes = (
            b"customer_name,subject,body\n"
            b'Jordan Lee, Double charge ,"Hi, I was charged twice".  \n'
            b"Sam Patel,Login Issue,\n"
        )

    with pytest.raises(ImportValidationError, match="Row 3 is missing body"):
        parse_tickets_bytes(csv_bytes, "tickets.csv")
        
