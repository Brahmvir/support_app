

# Support Ticket Assistant

A Streamlit app for generating and reviewing replies to support tickets created via the Claude API

## Project Structure

- [`ui.py`](ui.py): Streamlit interface (review panel, sidebar), status filtering, and ticket selection
- [`db.py`](db.py): SQLite schema, ticket queries, and status updates (`new`, `drafted`, `approved`, `rejected`)  
- [`importer.py`](importer.py): CSV parsing and validation 
- [`replier.py`](replier.py): generating replies via the Claude API
- [`tests/`](tests/): test suite for [`db.py`](db.py), [`importer.py`](importer.py), and [`replier.py`](replier.py)

## Setup

1. Install dependencies:

    ```bash
    pip install -r requirements.txt
    ```

2. Set your `ANTHROPIC_API_KEY` as an environment variable:

    ```bash
    export ANTHROPIC_API_KEY="sk-ant-..."
    ```

## Usage

Start the Streamlit app:

```bash
streamlit run ui.py
```

1. Configure the SQLite database path, model, and max tokens in the sidebar (optional)
2. Upload and import a ticket CSV file
3. Filter tickets by status, select a ticket, and click **Draft Reply**
4. Edit the reply or enter a rejection reason, then click **Approve Reply** or **Reject Reply**

## Testing

Run the test suite:

```bash
python3 -m pytest 
```
[![Watch the video](https://img.youtube.com/vi/I_0BQfhlsik/maxresdefault.jpg)](https://youtu.be/I_0BQfhlsik)

