import os
import sqlite3
import uuid

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


DB_PATH = os.path.join("outputs", "marg_kavach.db")


def is_cloud():
    """Checks whether PostgreSQL credentials are configured in Streamlit."""
    try:
        return "postgres" in st.secrets
    except StreamlitSecretNotFoundError:
        return False


def get_connection():
    """Connects to PostgreSQL in cloud or SQLite locally."""
    if is_cloud():
        import psycopg2

        pg_config = st.secrets["postgres"]
        return psycopg2.connect(
            host=pg_config["host"],
            database=pg_config["database"],
            user=pg_config["user"],
            password=pg_config["password"],
            port=pg_config.get("port", 5432),
            sslmode="require",
        )

    os.makedirs("outputs", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_device_id():
    """Generates a session ID or returns the custom unit name."""
    if "device_id" not in st.session_state or not st.session_state["device_id"]:
        st.session_state["device_id"] = f"Unit-{str(uuid.uuid4())[:6]}"
    return st.session_state["device_id"]


@st.cache_resource
def init_db():
    """Initialises the schema once per Streamlit process."""
    cloud = is_cloud()
    conn = get_connection()
    try:
        cursor = conn.cursor()
        id_column = (
            "SERIAL PRIMARY KEY"
            if cloud
            else "INTEGER PRIMARY KEY AUTOINCREMENT"
        )
        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS detections (
                id {id_column},
                device_id TEXT,
                timestamp TEXT NOT NULL,
                source_type TEXT DEFAULT 'Uploaded Image',
                image_name TEXT,
                road_category TEXT NOT NULL,
                road_name TEXT,
                pothole_count INTEGER NOT NULL,
                confidence REAL NOT NULL,
                latitude REAL,
                longitude REAL,
                priority TEXT NOT NULL,
                priority_reason TEXT,
                status TEXT DEFAULT 'P0 - Pending Verification',
                evidence_path TEXT
            )
            """
        )

        if cloud:
            cursor.execute(
                "ALTER TABLE detections "
                "ADD COLUMN IF NOT EXISTS device_id TEXT"
            )
            cursor.execute(
                "ALTER TABLE detections "
                "ADD COLUMN IF NOT EXISTS source_type "
                "TEXT DEFAULT 'Uploaded Image'"
            )
        else:
            columns = {
                row["name"]
                for row in cursor.execute("PRAGMA table_info(detections)")
            }
            if "device_id" not in columns:
                cursor.execute(
                    "ALTER TABLE detections ADD COLUMN device_id TEXT"
                )
            if "source_type" not in columns:
                cursor.execute(
                    "ALTER TABLE detections "
                    "ADD COLUMN source_type TEXT DEFAULT 'Uploaded Image'"
                )

        if cloud:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS maintenance_actions (
                    action_id SERIAL PRIMARY KEY,
                    defect_id INTEGER REFERENCES detections (id),
                    assigned_agency TEXT,
                    action_status TEXT DEFAULT 'Queued',
                    notes TEXT,
                    updated_at TEXT
                )
                """
            )
        else:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS maintenance_actions (
                    action_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    defect_id INTEGER,
                    assigned_agency TEXT,
                    action_status TEXT DEFAULT 'Queued',
                    notes TEXT,
                    updated_at TEXT,
                    FOREIGN KEY (defect_id) REFERENCES detections (id)
                )
                """
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_detection(data_dict):
    """Inserts a new defect record associated with the active device."""
    init_db()
    cloud = is_cloud()
    placeholder = "%s" if cloud else "?"
    placeholders = ", ".join([placeholder] * 14)
    conn = get_connection()
    try:
        conn.cursor().execute(
            f"""
            INSERT INTO detections (
                device_id,
                timestamp,
                source_type,
                image_name,
                road_category,
                road_name,
                pothole_count,
                confidence,
                latitude,
                longitude,
                priority,
                priority_reason,
                status,
                evidence_path
            )
            VALUES ({placeholders})
            """,
            (
                data_dict.get("device_id", get_device_id()),
                data_dict.get("timestamp"),
                data_dict.get("source_type", "Uploaded Image"),
                data_dict.get("image_name"),
                data_dict.get("road_category"),
                data_dict.get("road_name"),
                data_dict.get("pothole_count", 1),
                data_dict.get("confidence", 0.0),
                data_dict.get("latitude"),
                data_dict.get("longitude"),
                data_dict.get("priority"),
                data_dict.get("priority_reason"),
                data_dict.get("status", "P0 - Pending Verification"),
                data_dict.get("evidence_path"),
            ),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_defect_status(defect_id, new_status, notes=""):
    """Updates a defect's status and records the maintenance action."""
    init_db()
    cloud = is_cloud()
    placeholder = "%s" if cloud else "?"
    updated_at = "CURRENT_TIMESTAMP::text" if cloud else "DATETIME('now')"
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"UPDATE detections SET status = {placeholder} "
            f"WHERE id = {placeholder}",
            (new_status, defect_id),
        )
        if cursor.rowcount == 0:
            raise LookupError(f"No detection found with id {defect_id}")

        cursor.execute(
            f"""
            INSERT INTO maintenance_actions (
                defect_id,
                action_status,
                notes,
                updated_at
            )
            VALUES ({placeholder}, {placeholder}, {placeholder}, {updated_at})
            """,
            (defect_id, new_status, notes),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def load_all_detections(filter_by_device=True):
    """Queries detections, optionally filtering for the active device."""
    init_db()
    conn = get_connection()
    try:
        if filter_by_device:
            current_device = get_device_id()
            placeholder = "%s" if is_cloud() else "?"
            query = (
                "SELECT * FROM detections "
                f"WHERE device_id = {placeholder} ORDER BY id DESC"
            )
            return pd.read_sql_query(
                query,
                conn,
                params=(current_device,),
            )

        return pd.read_sql_query(
            "SELECT * FROM detections ORDER BY id DESC",
            conn,
        )
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DB_PATH}")
