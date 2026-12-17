import sqlite3
import os
import uuid

import pandas as pd
import streamlit as st


DB_PATH = os.path.join("outputs", "marg_kavach.db")


def is_cloud():
    """Checks if running on Streamlit Cloud with Postgres secrets configured."""
    return "postgres" in st.secrets


def get_connection():
    """Establishes connection to PostgreSQL in cloud or local SQLite."""
    if is_cloud():
        import psycopg2

        pg_conf = st.secrets["postgres"]
        return psycopg2.connect(
            host=pg_conf["host"],
            database=pg_conf["database"],
            user=pg_conf["user"],
            password=pg_conf["password"],
            port=pg_conf.get("port", 5432),
            sslmode="require",
        )

    os.makedirs("outputs", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_device_id():
    """Generates an automatic session ID or returns the custom unit name."""
    if "device_id" not in st.session_state or not st.session_state["device_id"]:
        st.session_state["device_id"] = f"Unit-{str(uuid.uuid4())[:6]}"
    return st.session_state["device_id"]


@st.cache_resource
def init_db():
    """Initialises schema once per application session."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        id_col = "SERIAL PRIMARY KEY" if is_cloud() else "INTEGER PRIMARY KEY AUTOINCREMENT"

        cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS detections (
                id {id_col},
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
            );
            """
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def save_detection(data_dict):
    """Inserts a new defect record associated with the active device."""
    init_db()
    try:
        conn = get_connection()
        cursor = conn.cursor()
        ph = "%s" if is_cloud() else "?"
        device_id = data_dict.get("device_id", get_device_id())
        query = f"""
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
        VALUES ({', '.join([ph] * 14)})
        """
        cursor.execute(
            query,
            (
                device_id,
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
        conn.close()
    except Exception as e:
        st.error(f"Failed to save detection: {e}")


def load_all_detections(filter_by_device=True):
    """Queries detections, optionally filtering for the current device."""
    init_db()
    try:
        conn = get_connection()
        if filter_by_device:
            current_dev = get_device_id()
            ph = "%s" if is_cloud() else "?"
            query = (
                "SELECT * FROM detections "
                f"WHERE device_id = {ph} ORDER BY id DESC"
            )
            df = pd.read_sql_query(query, conn, params=(current_dev,))
        else:
            df = pd.read_sql_query(
                "SELECT * FROM detections ORDER BY id DESC",
                conn,
            )
        conn.close()
        return df
    except Exception:
        return pd.DataFrame()
