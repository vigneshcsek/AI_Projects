"""
db_helper.py
=============
Shared database connection logic. Both app.py and monitor_all_vms.py
import this file instead of writing their own database code, so we
only maintain the connection logic in ONE place.
"""

import os
import pyodbc
from dotenv import load_dotenv

# Load DB_SERVER, DB_NAME, DB_USER, DB_PASSWORD from the .env file
load_dotenv()

DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")


def get_connection():
    """Opens and returns a new database connection."""
    conn_str = (
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={DB_SERVER};"
        f"DATABASE={DB_NAME};"
        f"UID={DB_USER};"
        f"PWD={DB_PASSWORD};"
        f"Encrypt=yes;"
        f"TrustServerCertificate=no;"
        f"Connection Timeout=30;"
    )
    return pyodbc.connect(conn_str)


def insert_prediction(vm_name, cpu_percent, network_in, network_out,
                       risk_prediction, risk_probability, risk_level):
    """Logs one live prediction result into vm_predictions_log."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO vm_predictions_log
            (vm_name, cpu_percent, network_in, network_out,
             risk_prediction, risk_probability, risk_level)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, vm_name, cpu_percent, network_in, network_out,
         risk_prediction, risk_probability, risk_level)
    conn.commit()
    cursor.close()
    conn.close()


def insert_metrics_bulk(rows):
    """
    Logs historical metrics rows into vm_metrics_history.
    'rows' should be a list of dicts, each with:
    vm_name, timestamp, cpu_percent, network_in, network_out, risk_label
    """
    conn = get_connection()
    cursor = conn.cursor()
    for row in rows:
        cursor.execute("""
            INSERT INTO vm_metrics_history
                (vm_name, timestamp, cpu_percent, network_in, network_out, risk_label)
            VALUES (?, ?, ?, ?, ?, ?)
        """, row["vm_name"], row["timestamp"], row["cpu_percent"],
             row["network_in"], row["network_out"], row.get("risk_label"))
    conn.commit()
    cursor.close()
    conn.close()