#Tests for replier are built to not use credits
import pytest
import replier
from types import SimpleNamespace
from unittest.mock import MagicMock


def mock_response(*texts:str) ->SimpleNamespace:
    blocks=[SimpleNamespace(type="text", text=t) for t in texts]
    return SimpleNamespace(content=blocks)


def test_prompt_fields():
    prompt=replier.build_ticket_prompt("Jordan Lee", "Double Charge", "Hi, I was charged twice.")
    assert "Customer Name: Jordan Lee" in prompt
    assert "Subject: Double Charge" in prompt
    assert "Body: Hi, I was charged twice" in prompt


def test_reply_output():
    mock_client=MagicMock()
    mock_client.messages.create.return_value=mock_response(" We will refund the second charge ")
    reply=replier.draft_ticket_reply("Jordan Lee", "Double Charge", "Hi, I was charged twice", client=mock_client)
    
    assert reply=="We will refund the second charge"
    

def test_reply_joins_blocks():
    mock_client=MagicMock()
    mock_client.messages.create.return_value=mock_response("First", "Second")
    reply=replier.draft_ticket_reply("Jordan Lee", "Double Charge", "Hi, I was charged twice", client=mock_client)
    
    assert reply=="First\n\nSecond"
      
    
def test_reply_empty():
    mock_client=MagicMock()
    mock_client.messages.create.return_value=mock_response(" ")
    with pytest.raises(replier.ReplyError, match="empty reply"):
        reply=replier.draft_ticket_reply("Jordan Lee", "Double Charge", "Hi, I was charged twice", client=mock_client)


def test_reply_failed_generation():
    mock_client=MagicMock()
    mock_client.messages.create.side_effect=RuntimeError("Network Timeout")
    with pytest.raises(replier.ReplyError, match="Failed to generate"):
        reply=replier.draft_ticket_reply("Jordan Lee", "Double Charge", "Hi, I was charged twice", client=mock_client)

    
    
