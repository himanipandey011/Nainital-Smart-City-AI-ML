# db/connection.py
# This connects Python to MySQL

import mysql.connector
from config import DB_CONFIG

def get_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        print("Database connected successfully!")
        return conn
    except Exception as e:
        print("Connection failed:", e)
        return None