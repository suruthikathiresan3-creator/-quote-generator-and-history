# Random Quote Generator with History

A small Flask application for discovering random quotes and keeping a private, local history of the quotes you view. Quotes come from the free [DummyJSON quotes API](https://dummyjson.com/quotes/random); saved quotes and UTC timestamps are stored in SQLite.

## Requirements

- Python 3.9 or newer
- An internet connection to fetch quotes

## Run locally

Open PowerShell in this project folder and create a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The `database.db` file and `quotes` table are created automatically the first time the app starts. The database is local to this project and remains available after restarts.

On macOS or Linux, use `python3 -m venv .venv`, `source .venv/bin/activate`, then install the requirements and run `python app.py`.

## How it works

- A new quote is fetched from DummyJSON whenever the page loads or **Generate new quote** is pressed.
- The quote is saved through the Flask API before it is shown. If saving fails, the current quote remains on screen and an error is shown.
- The history can be refreshed or cleared. Clearing asks for confirmation first.
- The app does not bundle sample quotes. If the external service or network is unavailable, the page displays an error and can be retried.

## API

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/api/quote` | Fetch a random quote from DummyJSON |
| `POST` | `/api/save-quote` | Save a JSON object with `quote` and `author` fields |
| `GET` | `/api/history` | Return saved quotes, newest first |
| `DELETE` | `/api/history` | Delete all saved quotes |

## Tests

Run the backend tests with:

```powershell
python -m unittest discover -s tests -v
```

The tests use a temporary SQLite database and mock the external quote service, so they do not require internet access.

## Project layout

```text
app.py
database.db                 # generated at runtime; not committed
requirements.txt
templates/
  index.html
static/
  style.css
  script.js
tests/
  test_app.py
```