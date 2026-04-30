# SQL-query-writer
# SQL Business Analyst (Multi-Agent)

A small FastAPI app that turns a natural-language question into a SQL query, runs it against a local SQLite database (`employee.db`), and returns a friendly narrative answer. The agent workflow is orchestrated with LangGraph and powered by Google Gemini.

You ask: *"How many employees were hired in 1995?"*
The app handles the rest — schema lookup, SQL generation, execution, and a plain-English answer — and shows every step the agents took.

---

## Project Structure

```
.
├── app.py            # FastAPI server + /ask endpoint (port 5000)
├── agents.py         # LangGraph workflow: Schema Expert → SQL Writer → Storyteller
├── tools.py          # SQLite helpers (get_schema, run_query)
├── index.html        # Single-page UI: pipeline, trace log, results
├── employee.db       # Sample SQLite database
├── requirement.txt   # Python dependencies
```

---

## Requirements

- **Python 3.11+**
- A **Google Gemini API key** (free tier works)

---

## Installation

1. **Clone the project**

   ```bash
   git clone <your-repo-url>
   cd <your-repo>
   ```

2. **(Optional) Create a virtual environment**

   ```bash
   python -m venv .venv
   source .venv/bin/activate          # macOS / Linux
   .venv\Scripts\activate             # Windows
   ```

3. **Install the Python dependencies**

   ```bash
   pip install -r requirement.txt
   ```

   If you also want to regenerate the pitch deck, install `python-pptx`:

   ```bash
   pip install python-pptx
   ```

4. **Set your Gemini API key**

   Open `agents.py` and replace the API key in this line with your own:

   ```python
   genai.configure(api_key="YOUR_GEMINI_API_KEY")
   ```

   The app uses the `gemma-3-4b-it` model by default. You can change the model in the same file:

   ```python
   model = genai.GenerativeModel('gemma-3-4b-it')
   ```

---

## How to Run

From the project root:

```bash
python app.py
```

You should see something like:

```
INFO:     Uvicorn running on http://0.0.0.0:5000 (Press CTRL+C to quit)
```

Open the app in your browser:

```
http://localhost:5000
```

Type a question (for example, *"How many employees were hired in 1995?"*) and click **Analyze**. You'll see:

- the agent pipeline lighting up step by step,
- a trace log of each agent's action and the SQL it tried,
- the SQL query, raw database result, and detected schema,
- a plain-English answer at the top.

---

## How It Works

1. **Schema Expert** reads the tables and columns from `employee.db`.
2. **SQL Writer** asks Gemini to generate a SQL query for the question.
3. The query is executed against SQLite. If it errors out, the writer is invoked again with the error context — capped at **3 attempts** so the app never loops forever and burns the API quota.
4. **Storyteller** asks Gemini to explain the result in plain English (or apologise politely if all retries failed).

The entire run, including each retry, is returned as a structured `trace_log` and rendered in the UI.

---

## Using a Different Database

`tools.py` points at `employee.db` by default. To use your own SQLite file, change:

```python
DB_PATH = "employee.db"
```

at the top of `tools.py` to your filename. The Schema Expert agent will pick up your tables and columns automatically.

---

## Optional: Regenerate the Pitch Deck

The repo includes a small script that builds a PowerPoint pitch deck from a fixed outline:

```bash
pip install python-pptx
python build_deck.py
```

This produces `SQL_Analyst_Pitch.pptx` in the project root.

---

## Troubleshooting

- **`ModuleNotFoundError`** — re-run `pip install -r requirement.txt`.
- **Port 5000 already in use** — change the port at the bottom of `app.py`:
  ```python
  uvicorn.run(app, host="0.0.0.0", port=5000)
  ```
- **`429` / rate-limit errors from Gemini** — you've hit the free-tier quota. Wait a minute or use a different API key.
- **Database errors on every question** — make sure `employee.db` exists in the project root and isn't empty.

