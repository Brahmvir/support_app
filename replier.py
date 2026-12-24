from anthropic import Anthropic 
from dotenv import load_dotenv

load_dotenv()

MODEL="claude-haiku-5-5"
MAX_TOKENS=1024
SYSTEM_PROMPT=(
    """
    You are a customer support drafting assistant preparing replies for human review before they are sent to customers.

    Goal:
    Draft a clear and concise response based on the support ticket.

    Rules:
    - Rely only on information provided in the ticket.
    - Do not invent account details, statuses, timelines, refunds, or policy exceptions.
    - Ask brief, clarifying questions if important details are missing instead of guessing.
    - Keep the tone calm, helpful, and concise.

    Edge Cases:
    - Frustrated or upset customer: Acknowledge their frustration first, stay calm, and outline clear next steps.

    Output Format:
    1. Draft Reply: The proposed response to the customer.
    2. Reviewer Notes: Short bullet points noting any assumptions, missing details, or things to double-check before sending.
    """
)

class ReplyError(RuntimeError):
    """Drafting a ticket reply failed or returned unusable output"""


def build_ticket_prompt(customer_name: str, subject: str, body: str) -> str:
    if not customer_name or not subject or not body:
        raise ValueError("customer_name, subject, and body must all be non-empty")
    
    return (
        f"""
            Customer Name: {customer_name}
            Subject: {subject}
            Body: {body}
            Draft a clear reply to this ticket.
        """
    )

def draft_ticket_reply(customer_name: str, subject: str, body: str, *, 
                       client: Anthropic | None=None, model: str=MODEL,
                       max_tokens: int=MAX_TOKENS) -> str:
    #Build ticket prompt/content and create client
    prompt=build_ticket_prompt(customer_name, subject, body)
    anthropic_client=client or Anthropic()
    
    #Create Response to the Ticket 
    try:
        response=anthropic_client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role":"user", "content": prompt}]
        )
    except Exception as exc:
        raise ReplyError(f"Failed to generate a response to the provided ticket:{exc}") from exc
    
    #Extract and Clean Text Response 
    text_parts=[]
    for block in getattr(response, "content", []):
        if getattr(block, "type", None)!="text":
            continue
        cleaned_text=getattr(block, "text", "").strip()
        if cleaned_text:
            text_parts.append(cleaned_text)
        
    #Create Final Suggested Reply
    reply="\n\n".join(text_parts)
    if not reply:
        raise ReplyError("The model outputed an empty reply")
    
    return reply

    