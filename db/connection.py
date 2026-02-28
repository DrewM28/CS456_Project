# db/connection.py
import psycopg2


def get_connection():
    return psycopg2.connect(
        host="ep-restless-scene-ahlbpid3-pooler.c-3.us-east-1.aws.neon.tech",
        dbname="neondb",
        user="neondb_owner",
        password="npg_2HNprkqc6nKG",
        sslmode="require",
        channel_binding="require"
    )
