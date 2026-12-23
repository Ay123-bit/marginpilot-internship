from pathlib import Path
import os
import duckdb

def summarize_cases(path: str = "marginpilot.db", database_url: str | None = None) -> list[dict]:
    """DuckDB analytical query over either SQLite or PostgreSQL cases."""
    con = duckdb.connect()
    url = database_url or os.getenv("DATABASE_URL", "sqlite:///./marginpilot.db")
    if url.startswith("postgresql"):
        con.execute("INSTALL postgres; LOAD postgres")
        pg_url = url.replace("postgresql+psycopg://", "postgresql://", 1)
        escaped = pg_url.replace("'", "''")
        con.execute(f"ATTACH '{escaped}' AS operational (TYPE POSTGRES, READ_ONLY)")
    else:
        con.execute("INSTALL sqlite; LOAD sqlite")
        con.execute("ATTACH ? AS operational (TYPE SQLITE, READ_ONLY)", [str(Path(path).resolve())])
    rows = con.execute("SELECT intent, status, count(*) AS cases, avg(confidence) AS mean_confidence FROM operational.cases GROUP BY intent, status ORDER BY cases DESC").fetchdf()
    return rows.to_dict(orient="records")
