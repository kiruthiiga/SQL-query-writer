import sqlite3

DB_PATH = "employee.db"

def get_schema():
    """Returns the database schema (table names and columns)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    schema_info = {}
    for table in tables:
        t_name = table[0]
        cursor.execute(f"PRAGMA table_info({t_name});")
        schema_info[t_name] = [col[1] for col in cursor.fetchall()]
    conn.close()
    return schema_info

def run_query(sql_query: str):
    """Executes a SQL query and returns the data."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(sql_query)
        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        return {"columns": columns, "data": results}
    except Exception as e:
        return {"error": str(e)}

