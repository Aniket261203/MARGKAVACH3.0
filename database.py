
import sqlite3
import os
import uuid
import pandas as pd
import streamlit as st


DB_PATH = os.path.join("outputs", "marg_kavach.db")


def is_cloud():
    """Checks if running on Streamlit Cloud with PostgreSQL secrets configured."""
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
            sslmode="require"
        )

    else:
        os.makedirs("outputs", exist_ok=True)

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row

        return conn


def get_device_id():
    """
    Generates an automatic session ID or returns
    the custom unit name if set by the user.
    """

    if (
        "device_id" not in st.session_state
        or not st.session_state["device_id"]
    ):
        st.session_state["device_id"] = (
            f"Unit-{str(uuid.uuid4())[:6]}"
        )

    return st.session_state["device_id"]


@st.cache_resource
def init_db():
    """
    Initialises database schema once per application session
    on SQLite or PostgreSQL.
    """

    conn = get_connection()
    cursor = conn.cursor()

    id_col = (
        "SERIAL PRIMARY KEY"
        if is_cloud()
        else "INTEGER PRIMARY KEY AUTOINCREMENT"
    )

    try:
        cursor.execute(f"""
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
        """)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def save_detection(data_dict):
    """
    Inserts a new defect record associated with
    the active device/unit name.
    """

    init_db()

    conn = get_connection()
    cursor = conn.cursor()

    ph = "%s" if is_cloud() else "?"

    device_id = data_dict.get(
        "device_id",
        get_device_id()
    )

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

    try:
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
                data_dict.get(
                    "status",
                    "P0 - Pending Verification"
                ),
                data_dict.get("evidence_path")
            )
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def load_all_detections(filter_by_device=True):
    """
    Queries detection records.

    filter_by_device=True:
        Shows records for the current device.

    filter_by_device=False:
        Shows all global records.
    """

    init_db()

    conn = get_connection()

    try:
        if filter_by_device:
            current_dev = get_device_id()

            ph = "%s" if is_cloud() else "?"

            query = f"""
                SELECT *
                FROM detections
                WHERE device_id = {ph}
                ORDER BY id DESC
            """

            df = pd.read_sql_query(
                query,
                conn,
                params=(current_dev,)
            )

        else:
            df = pd.read_sql_query(
                """
                SELECT *
                FROM detections
                ORDER BY id DESC
                """,
                conn
            )

    except Exception:
        raise

    finally:
        conn.close()

    return df
