# src/database.py

import sqlite3

def get_connection(db_path='data/rental_system.db'):
    """
    SQLiteデータベースに接続する関数。
    """
    conn = sqlite3.connect(db_path)
    return conn