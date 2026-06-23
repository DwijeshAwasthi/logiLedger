import os 
import psycopg2
from psycopg2.extras import RealDictCursor
import time

DB_HOST=os.getenv("DB_HOST", "localhost")
DB_NAME=os.getenv("DB_NAME", "logiledger")
DB_USER = os.getenv("DB_USER", "ledger_admin")
DB_PASSWORD = os.getenv("DB_PASSWORD", "ledger_password")

def get_db_connection():
    try:
        conn=psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            cursor_factory=RealDictCursor
        )
        return conn
    except Exception as e:
        print (f"Database connection failed error: {e}")
        raise e
    
def get_db():

    db = get_db_connection()
    try:
        yield db
    finally:
        db.close()