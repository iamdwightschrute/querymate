# QueryMate — Natural Language to SQL Engine

A command-line tool that lets you query any SQLite database using plain English. Ask a question, get the SQL query and results instantly.

Powered by **Llama 3.1** running locally via Ollama — no API keys, no cloud costs, everything runs on your machine.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Ollama](https://img.shields.io/badge/LLM-Llama%203.1-orange)
![License](https://img.shields.io/badge/license-MIT-green)

---

## How It Works

```
You type: "Which product category has the highest average rating?"
     ↓
Schema reader extracts table structures + sample data from your database
     ↓
Llama 3.1 (running locally on your GPU) reads the schema + your question → writes SQL
     ↓
Engine executes the SQL against your database (read-only, SELECT only)
     ↓
Results displayed in a formatted table in your terminal
```

The tool is **database-agnostic** — drop any `.db` file into the `data/` folder and it works. No hardcoded table names, no config files. The schema reader figures out the structure automatically.

---

## Features

- **Natural language to SQL** — ask questions in plain English, get SQL + results
- **Works with any SQLite database** — auto-reads schema, no setup needed per database
- **Multi-database support** — switch between databases with the `switch` command
- **Runs 100% locally** — uses Ollama + Llama 3.1, no API keys or internet required
- **Read-only safety** — only SELECT queries are allowed, blocks any DDL/DML
- **Formatted output** — SQL syntax highlighting and clean result tables via Rich
- **Session history** — track all queries asked during a session
- **Generic CSV converter** — bring your own CSV and convert it to SQLite with one command

---

## Quick Start

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) installed
- NVIDIA GPU recommended (works on CPU too, just slower)

### Setup

```bash
# 1. Clone the repo
git clone https://github.com/iamdwightschrute/querymate.git
cd querymate

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Pull the LLM model (~4.9 GB download)
ollama pull llama3.1:8b

# 5. Download the datasets (see Datasets section below)
#    Place the CSV files in the data/ folder

# 6. Load the datasets into SQLite
python load_all.py

# 7. Start querying
python src/cli.py
```

---

## Demo

```
> What are the top 5 categories of best selling products?

  SELECT p.category, COUNT(*) AS total_products
  FROM products p INNER JOIN reviews r ON p.product_id = r.product_id
  GROUP BY p.category ORDER BY total_products DESC LIMIT 5

┌────────────────────────────────────────────────────────┬────────────────┐
│ category                                               │ total_products │
├────────────────────────────────────────────────────────┼────────────────┤
│ Computers&Accessories|Cables|USBCables                 │ 1847           │
│ Electronics|WearableTechnology|SmartWatches             │ 596            │
│ Electronics|Smartphones                                │ 505            │
│ Electronics|Televisions|SmartTelevisions                │ 490            │
│ Electronics|Headphones|In-Ear                          │ 400            │
└────────────────────────────────────────────────────────┴────────────────┘
```

---

## CLI Commands

| Command   | Description                          |
|-----------|--------------------------------------|
| `schema`  | Show full database schema            |
| `tables`  | Quick list of tables with row counts |
| `history` | Show all queries from this session   |
| `switch`  | Switch to a different database       |
| `quit`    | Exit the tool                        |

---

## Datasets

The `data/` folder holds SQLite databases. Three demo datasets are included — download the CSVs from the links below, place them in `data/`, and run `python load_all.py` to convert them.

| Dataset | Description | Size | Download |
|---------|------------|------|----------|
| **Black Friday Sales** | 537K retail transactions with customer demographics (age, gender, city, occupation) and purchase amounts | 537K transactions, 5.8K customers, 3.6K products | [Kaggle](https://www.kaggle.com/datasets/sdolezel/black-friday) |
| **Netflix Movies & TV Shows** | 5,850 titles with genres, IMDB/TMDB scores, and 77K actor/director credits | 5.8K titles, 77.8K credits | [Kaggle](https://www.kaggle.com/datasets/victorsoeiro/netflix-tv-shows-and-movies) |
| **Amazon Sales** | 1,350+ products with names, categories, prices, ratings, and 11.5K user reviews | 1.3K products, 11.5K reviews | [Kaggle](https://www.kaggle.com/datasets/karkavelrajaj/amazon-sales-dataset) |

### Expected CSV filenames in `data/`:

```
data/
├── BlackFriday.csv          ← Black Friday dataset
├── Netflix-titles.csv       ← Netflix titles
├── Netflix-credits.csv      ← Netflix credits
└── amazon.csv               ← Amazon sales
```

### Bring Your Own Data

Have your own CSV? Convert it to SQLite with one command:

```bash
python csv_to_db.py data/yourfile.csv
```

This creates `data/yourfile.db` automatically — no custom code needed. Then run `python src/cli.py` and your database will appear as an option.

Already have a `.db` file? Just drop it into `data/` and it's ready to query.

---

## Project Structure

```
querymate/
├── src/
│   ├── __init__.py       # Package marker
│   ├── schema.py         # Reads database structure for LLM context
│   ├── engine.py         # LLM pipeline: question → SQL → results
│   └── cli.py            # Interactive terminal interface
├── data/                  # Databases and CSVs (not tracked in git)
├── load_all.py            # Converts demo CSVs → SQLite databases
├── csv_to_db.py           # Generic CSV → SQLite converter
├── requirements.txt
├── .gitignore
└── README.md
```

---

## How Each File Works

| File | What It Does |
|------|-------------|
| **`schema.py`** | Connects to any SQLite database, reads every table's columns, types, foreign keys, and 3 sample rows. Packages it into a text description that the LLM can understand — like a cheat sheet for the AI. |
| **`engine.py`** | Takes your English question + the schema cheat sheet, sends both to Llama 3.1 via Ollama, parses the SQL from the response, executes it (read-only), and returns the results. |
| **`cli.py`** | The interactive interface — handles database selection, formats SQL with syntax highlighting, displays results in clean tables, and manages session history. |
| **`load_all.py`** | Converts the three demo CSV datasets into normalized SQLite databases with proper table relationships and clean data types. |
| **`csv_to_db.py`** | Generic utility — takes any CSV, auto-detects column types, and creates a SQLite database. For when you want to bring your own data. |

---

## Tech Stack

- **Python 3.10+**
- **Ollama + Llama 3.1 8B** — local open-source LLM for SQL generation
- **SQLite** — lightweight, portable, zero-config database
- **Rich** — terminal formatting, syntax highlighting, and tables

---

## License

MIT