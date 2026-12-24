import sqlite3
import pytest
import db


def test_init_and_insert_tickets(tmp_path):
    db_file=tmp_path / "test_tickets.db"
    db.init_db(db_file)

    #Insert created tickets
    inserted=db.insert_tickets(
        db_file,
        [
            {
                "customer_name": " Jordan Lee ",
                "subject": " Charged twice ",
                "body": " I see two charges on my card for October. ",
            },
            {
                "customer_name": "Sam Patel",
                "subject": "Login error",
                "body": "Password reset link expired.",
            },
        ],
    )
    assert inserted==2
    assert db.insert_tickets(db_file, [])==0

    tickets=db.list_tickets(db_file, None)
    assert len(tickets)==2
    assert tickets[0]["customer_name"]=="Jordan Lee"
    assert tickets[0]["subject"]=="Charged twice"
    assert tickets[0]["body"]=="I see two charges on my card for October."
    assert tickets[0]["status"]=="new"
    assert tickets[0]["suggested_reply"] is None
    assert tickets[0]["final_reply"] is None
    assert tickets[0]["rejection_reason"] is None
    
    assert db.get_status_counts(db_file) == {
        "new": 2,
        "drafted": 0,
        "approved": 0,
        "rejected": 0,
    }


def test_save_suggested_reply(tmp_path):
    db_file=tmp_path / "test_tickets.db"
    db.init_db(db_file)
    db.insert_tickets(
        db_file,
        [
            {
                "customer_name": "Alex Rivera",
                "subject": "Refund request",
                "body": "Can I get a refund on my annual plan?",
            },
            
            {
                "customer_name":"Taylor Gomez",
                "subject":"Account cancellation request",
                "body":"Please cancel my subscription so that I won't be billed again next month.",
            },
        ],
    )
    tid=db.list_tickets(db_file, None)[0]["id"]

    # Draft Reply
    db.save_suggested_reply(db_file, tid, "Hi Alex, no refunds.")
    drafted=db.get_ticket(db_file, tid)
    assert drafted["status"]=="drafted"
    assert drafted["suggested_reply"]=="Hi Alex, no refunds."
    assert drafted["final_reply"] is None
    
    
   
def test_approve_and_reject_ticket(tmp_path):
    db_file=tmp_path / "test_tickets.db"
    db.init_db(db_file)
    db.insert_tickets(
        db_file,
        [
            {
                "customer_name": "Alex Rivera",
                "subject": "Refund request",
                "body": "Can I get a refund on my annual plan?",
            },
            
            {
                "customer_name":"Taylor Gomez",
                "subject":"Billing Error",
                "body":"My monthly bill is double the amount it should be.",
            },
        ],
    )
    
    tickets=db.list_tickets(db_file, None)
    tid_1=tickets[0]["id"]
    tid_2=tickets[1]["id"]
    
    # Approve Reply
    db.approve_ticket(
        db_file,
        tid_1,
        "Hi Alex, sorry no refunds.      "
    )
    approved = db.get_ticket(db_file, tid_1)
    assert approved["status"]=="approved"
    assert approved["final_reply"]=="Hi Alex, sorry no refunds."
    assert approved["rejection_reason"] is None
    
    #Check case where final_reply is empty
    with pytest.raises(ValueError, match="final_reply cannot be empty"):
            db.approve_ticket(db_file, tid_1, "   ")

    #Reject Reply
    db.reject_ticket(db_file, tid_2, " Needs review from accounting ")
    rejected=db.get_ticket(db_file, tid_2)
    assert rejected["status"]=="rejected"
    assert rejected["final_reply"] is None
    assert rejected["rejection_reason"]=="Needs review from accounting"
    

