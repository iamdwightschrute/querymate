"""
Generic Text-to-SQL engine.
Works with any SQLite database — reads the schema automatically
and uses a local LLM (Ollama) to convert questions to SQL.
"""

import sqlite3
import json
from pathlib import Path
import ollama
from .schema import get_schema_description


SYSTEM_PROMPT = """You are an expert SQL analyst. Given a database schema and a user's question, generate a valid SQLite query.

RULES:
1. Return ONLY a JSON object with two keys:
   - "sql": the SQLite query
   - "explanation": a one-line plain-English summary of what the query does
2. Use ONLY tables and columns that exist in the schema.
3. Use SQLite syntax (strftime for dates, || for concat, etc.).
4. Alias all computed columns for readability (e.g., COUNT(*) AS total_orders).
5. Default to LIMIT 50 unless the user asks for more.
6. Use JOINs when the question involves multiple tables.
7. ONLY write SELECT statements — never INSERT, UPDATE, DELETE, DROP, or ALTER.
8. When joining tables, ALWAYS use table aliases and prefix every column with its alias to avoid ambiguity.

Return ONLY the raw JSON — no markdown fences, no extra text."""


class TextToSQL:
    """Question in, answer out. Works with any SQLite database."""

    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.db_name = self.db_path.stem
        self.model = "llama3.1:8b"
        self.schema = get_schema_description(self.db_path)
        self.history = []

    def generate_sql(self, question):
        """Send question + schema to Llama, get back SQL."""
        user_msg = f"DATABASE SCHEMA:\n{self.schema}\n\nQUESTION: {question}"

        response = ollama.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
        )

        raw = response["message"]["content"].strip()

        # Strip markdown fences if the model added them
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"sql": raw, "explanation": "(could not parse response)"}

    def execute_sql(self, sql):
        """Run the SQL query against the database. Only SELECT allowed."""
        normalized = sql.strip().upper()
        if not (normalized.startswith("SELECT") or normalized.startswith("WITH")):
            raise ValueError("Only SELECT queries are allowed for safety.")

        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(sql)
        columns = [desc[0] for desc in cur.description]
        rows = cur.fetchall()
        conn.close()
        return columns, rows

    def ask(self, question):
        """Full pipeline: question -> SQL -> execute -> results."""
        generated = self.generate_sql(question)
        sql = generated.get("sql", "")
        explanation = generated.get("explanation", "")

        try:
            columns, rows = self.execute_sql(sql)
            result = {
                "question": question,
                "sql": sql,
                "explanation": explanation,
                "columns": columns,
                "rows": rows,
                "error": None,
            }
        except Exception as e:
            result = {
                "question": question,
                "sql": sql,
                "explanation": explanation,
                "columns": [],
                "rows": [],
                "error": str(e),
            }

        self.history.append(result)
        return result