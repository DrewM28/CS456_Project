# db/connection.py
import psycopg2
import os

def get_connection():
    return psycopg2.connect(
        os.environ["NEON_DATABASE_URL"],
        sslmode="require"
    )
