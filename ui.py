import streamlit as st
from pathlib import Path
import db
from importer import parse_tickets_bytes, ImportValidationError
import replier
from typing import Any

DB_PATH=Path("tickets.db")

#Shows sidebar with options to change the db name, model, and max number of tokens
def display_sidebar() -> tuple[Path, str, int]:
    with st.sidebar:
        st.header("Database, Model, and Max Tokens")
        db_input=st.text_input("SQLite DB path", value=str(DB_PATH))
        model_input=st.selectbox(
            "Model",
            options=list(dict.fromkeys([replier.MODEL, "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "claude-fable-5-2"])),
            index=0
        )
        mtok_input=st.number_input(
            "Max Tokens",
            min_value=512,
            max_value=4096,
            value=replier.MAX_TOKENS,
            step=256
        )
        
        db_path=Path(db_input.strip() or str(DB_PATH))
        return db_path, model_input, mtok_input
     
     
#Shows status (new, drafted, approved, rejected) counts of imported tickets     
def display_status_bar(db_path: Path):
    counts=db.get_status_counts(db_path)
    cols=st.columns(len(db.VALID_STATUSES))
    for col, status in zip(cols, db.VALID_STATUSES):
        col.metric(status, counts[status])
 
   
#Displays a working button to import a csv file containing tickets and
#adds those tickets to the initialized db 
def display_csv_import(db_path: Path):
    st.subheader("1. Import Tickets (CSV Only)")
    csv_input=st.file_uploader("Upload ticket CSV", type=["csv"])
    
    if csv_input is not None and st.button("Import CSV", type="primary"):
        try:
            tickets=parse_tickets_bytes(csv_input.getvalue(), csv_input.name)
            inserted=db.insert_tickets(db_path, tickets)
            st.success(f"Imported {inserted} tickets from {csv_input.name}")
            st.rerun()
        except (ImportValidationError, UnicodeDecodeError) as exc:
            st.error(f"Import failed:{exc}") 
            

#Initializes session state keys and return key names
def init_ticket_state(ticket: dict[str, Any]) -> tuple[str, str, str]:
    ticket_id=ticket["id"]
    suggested_key=f"suggested_{ticket_id}"
    final_key=f"final_{ticket_id}"
    reason_key=f"reason_{ticket_id}"
    
    if suggested_key not in st.session_state:
        st.session_state[suggested_key]=ticket.get("suggested_reply") or ""
    if final_key not in st.session_state:
        st.session_state[final_key]=ticket.get("final_reply") or ticket.get("suggested_reply") or ""
    if reason_key not in st.session_state:
        st.session_state[reason_key]=ticket.get("rejection_reason") or ""
    
    return suggested_key, final_key, reason_key
 
 
#Generates reply via Claude APi 
def handle_draft(db_path: Path, ticket: dict[str, Any], model: str,
                 max_tokens: int, suggested_key: str, final_key: str):
    with st.spinner("Generating draft..."):
        try:
            draft=replier.draft_ticket_reply(
                ticket["customer_name"],
                ticket["subject"],
                ticket["body"],
                model=model,
                max_tokens=max_tokens
            )
            
            if not draft:
                raise replier.ReplyError("Generated draft was empty")
            db.save_suggested_reply(db_path, ticket["id"], draft)
            st.session_state[suggested_key]=draft
            st.session_state[final_key]=draft
            st.session_state["active_ticket_id"]=ticket["id"]
            st.success("Draft was successfully generated")
            st.rerun()
        except (replier.ReplyError, ValueError) as exc:
            st.error(f"Generation failed: {exc}")


#Handles the approving or rejecting a ticket and creates the buttons for those actions
def handle_reply_buttons(db_path: Path, ticket_id: int, final_key: str, reason_key: str):
    col1, col2=st.columns(2)
    
    with col1:#Approve
        if st.button("Approve Reply", type="primary", key=f"approve_{ticket_id}"):
            try:
                db.approve_ticket(db_path, ticket_id, st.session_state[final_key])
                st.success("Ticket approved")
                st.session_state["active_ticket_id"]=ticket_id
                st.rerun()
            except ValueError as exc:
                st.error(f"Error in approving ticket: {exc}")
    
    with col2:#Reject
        if st.button("Reject Reply", type="primary", key=f"reject_{ticket_id}"):
            try:
                db.reject_ticket(db_path, ticket_id, st.session_state[reason_key])
                st.success("Ticket rejected")
                st.session_state["active_ticket_id"]=ticket_id
                st.rerun()
            except ValueError as exc:
                st.error(f"Error in rejecting ticket: {exc}")


#Displays ticket information(customer_name, subject, and body) along with rejection reason if there is one
def display_ticket(ticket: dict[str, Any]):
    st.markdown(f"**Ticket #{ticket['id']}** — Status: `{ticket['status']}`")
    st.markdown("**Customer**")
    st.write(ticket["customer_name"])
    st.markdown("**Subject**")
    st.write(ticket["subject"])
    st.markdown("**Message**")
    st.write(ticket["body"])
    
    if ticket.get("rejection_reason"):
        st.warning(f"Rejection reason: {ticket['rejection_reason']}")         


#Creates and displays the working reply panel of ticket details, drafting, approving, and rejecting
def display_reply_panel(db_path: Path, ticket: dict[str, Any], model: str, max_tokens: int):
    suggested_key, final_key, reason_key=init_ticket_state(ticket)
    col1, col2=st.columns(2)
    
    with col1:#Ticket Details
        display_ticket(ticket)
        
    with col2:
        if st.button("Draft Reply", key=f"draft_{ticket['id']}"):
            handle_draft(db_path, ticket, model, 
                         max_tokens, suggested_key, final_key)
        st.text_area("Suggested Reply", key=suggested_key, height=250)
        st.text_area("Final Reply", key=final_key, height=250)
        st.text_input("Rejection Reason", key=reason_key)
        handle_reply_buttons(db_path, ticket["id"], final_key, reason_key)


#Displays the full reply panel along with status filtering and a ticket selector
def display_full_workspace(db_path: Path, model: str, max_tokens: int): 
    st.subheader("Reply Workspace")
    
    #Filtering Status
    status_filter=st.selectbox(
        "Filter by Status",
        options=["all", *db.VALID_STATUSES],
        key="status_filter"
        
    )
    active_status=None if status_filter=="all" else status_filter
    
    #Ticket Selection
    tickets=db.list_tickets(db_path, status=active_status)
    if not tickets:
        st.info("No tickets match the current filter")
        return
    
    ticket_by_id={t["id"]: t for t in tickets}
    ticket_ids=[t["id"] for t in tickets]
    preferred_id=st.session_state.get("active_ticket_id")
    default_index=ticket_ids.index(preferred_id) if preferred_id in ticket_ids else 0
    
    selected_ticket_id=st.selectbox(
        "Select Ticket",
        options=ticket_ids,
        index=default_index,
        format_func=lambda tid: (
            f"#{tid} [{ticket_by_id[tid]['status']}] "
            f"({ticket_by_id[tid]['customer_name']}:{ticket_by_id[tid]['subject']})"
        ),
        key="ticket_selector"
    )
    st.session_state["active_ticket_id"]=selected_ticket_id
    ticket=db.get_ticket(db_path, selected_ticket_id)
    
    #Full Reply Panel
    display_reply_panel(db_path, ticket, model, max_tokens)
        
        
              
def main():
    st.set_page_config(page_title="Support Ticket Assistant", layout="wide")
    st.title("Support Ticket Assistant")
    st.caption("Import a CSV file with tickets, generate AI replies to questions via Claude, and review those replies before putting them into a database")
    
    db_path, model, max_tokens=display_sidebar()
    db.init_db(db_path)
    display_status_bar(db_path)
    display_csv_import(db_path)
    display_full_workspace(db_path, model, max_tokens)
    
    
if __name__=="__main__":
    main() 