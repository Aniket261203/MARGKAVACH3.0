
import sqlite3
import os
import uuid

import pandas as pd
import streamlit as st


# ---------------------------------------------------------
# Database Configuration
# ---------------------------------------------------------

DB_PATH = os.path.join("outputs", "marg_kavach.db")


# ---------------------------------------------------------
# Check Database Environment
# ---------------------------------------------------------

def is_cloud():
    """
    Checks whether PostgreSQL credentials are configured
    in Streamlit secrets.
    """
    return "postgres" in st.secrets


# ---------------------------------------------------------
# Database Connection
# ---------------------------------------------------------

def get_connection():
    """
    Connects to PostgreSQL in cloud deployment
    or SQLite during local development.
    """

    if is_cloud():

        import psycopg2

        pg_conf = st.secrets["postgres"]

        conn = psycopg2.connect(
            host=pg_conf["host"],
            database=pg_conf["database"],
            user=pg_conf["user"],
            password=pg_conf["password"],
            port=pg_conf.get("port", 5432),
            sslmode="require"
        )

        return conn

    else:

        os.makedirs("outputs", exist_ok=True)

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row

        return conn


# ---------------------------------------------------------
# Device / Unit ID Management
# ---------------------------------------------------------

def get_device_id():
    """
    Generates a unique session-based Unit ID
    or returns the currently configured Unit ID.
    """

    if (
        "device_id" not in st.session_state
        or not st.session_state["device_id"]
    ):

        st.session_state["device_id"] = (
            f"Unit-{str(uuid.uuid4())[:6]}"
        )

    return st.session_state["device_id"]


# ---------------------------------------------------------
# Database Initialization
# ---------------------------------------------------------

def init_db():
    """
    Creates the detections table if it does not exist.

    Also adds missing columns to an existing database
    to support basic SQLite and PostgreSQL migrations.
    """

    conn = None

    try:

        conn = get_connection()
        cursor = conn.cursor()

        cloud_mode = is_cloud()

        # Primary key configuration
        id_column = (
            "SERIAL PRIMARY KEY"
            if cloud_mode
            else "INTEGER PRIMARY KEY AUTOINCREMENT"
        )

        # Create detections table
        create_table_query = f"""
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
            );
        """

        cursor.execute(create_table_query)
        conn.commit()

        # -------------------------------------------------
        # Check Existing Database Columns
        # -------------------------------------------------

        if cloud_mode:

            cursor.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                AND table_name = 'detections';
            """)

            existing_columns = {
                row[0] for row in cursor.fetchall()
            }

        else:

            cursor.execute(
                "PRAGMA table_info(detections);"
            )

            existing_columns = {
                row["name"] for row in cursor.fetchall()
            }

        # -------------------------------------------------
        # Add Missing Columns
        # -------------------------------------------------

        missing_columns = {

            "device_id": "TEXT",

            "source_type": "TEXT DEFAULT 'Uploaded Image'",

            "image_name": "TEXT",

            "road_category": "TEXT DEFAULT ''",

            "road_name": "TEXT",

            "pothole_count": "INTEGER DEFAULT 1",

            "confidence": "REAL DEFAULT 0.0",

            "latitude": "REAL",

            "longitude": "REAL",

            "priority": "TEXT DEFAULT 'P3 - Low / Monitor'",

            "priority_reason": "TEXT",

            "status": "TEXT DEFAULT 'P0 - Pending Verification'",

            "evidence_path": "TEXT"
        }

        for column_name, column_type in missing_columns.items():

            if column_name not in existing_columns:

                alter_query = f"""
                    ALTER TABLE detections
                    ADD COLUMN {column_name} {column_type};
                """

                cursor.execute(alter_query)

        conn.commit()

    except Exception as e:

        if conn is not None:
            conn.rollback()

        st.error(
            f"Database initialization failed: {e}"
        )

        raise

    finally:

        if conn is not None:
            conn.close()


# ---------------------------------------------------------
# Save Detection Record
# ---------------------------------------------------------

def save_detection(data_dict):
    """
    Inserts a new pothole detection record
    associated with the active device or inspection unit.
    """

    conn = None

    try:

        # Ensure database and schema are initialized
        init_db()

        conn = get_connection()
        cursor = conn.cursor()

        placeholder = "%s" if is_cloud() else "?"

        device_id = data_dict.get(
            "device_id",
            get_device_id()
        )

        # Insert query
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

            VALUES (
                {', '.join([placeholder] * 14)}
            );
        """

        values = (

            device_id,

            data_dict.get("timestamp"),

            data_dict.get(
                "source_type",
                "Uploaded Image"
            ),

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

        cursor.execute(query, values)

        conn.commit()

    except Exception as e:

        if conn is not None:
            conn.rollback()

        st.error(
            f"Failed to save detection: {e}"
        )

        raise

    finally:

        if conn is not None:
            conn.close()


# ---------------------------------------------------------
# Load All Detection Records
# ---------------------------------------------------------

def load_all_detections(filter_by_device=True):
    """
    Retrieves pothole detection records.

    filter_by_device=True:
        Loads records belonging to the current unit.

    filter_by_device=False:
        Loads records from all inspection units.
    """

    conn = None

    try:

        # Ensure database exists
        init_db()

        conn = get_connection()

        if filter_by_device:

            current_device = get_device_id()

            placeholder = (
                "%s" if is_cloud() else "?"
            )

            query = f"""
                SELECT *
                FROM detections
                WHERE device_id = {placeholder}
                ORDER BY id DESC;
            """

            df = pd.read_sql_query(
                query,
                conn,
                params=(current_device,)
            )

        else:

            query = """
                SELECT *
                FROM detections
                ORDER BY id DESC;
            """

            df = pd.read_sql_query(
                query,
                conn
            )

        return df

    except Exception as e:

        st.error(
            f"Failed to load detection records: {e}"
        )

        return pd.DataFrame()

    finally:

        if conn is not None:
            conn.close()
