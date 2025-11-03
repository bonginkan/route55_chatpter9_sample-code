# src/data_preprocessing.py

import sqlite3
import pandas as pd

def connect_db(db_path='data/rental_system.db'):
    """
    SQLiteデータベースに接続する関数。
    """
    conn = sqlite3.connect(db_path)
    return conn

def load_data(conn=None):
    """
    データベースからユーザー、物件、行動データをロードする関数。
    """
    if conn is None:
        conn = connect_db()
    users = pd.read_sql_query("SELECT * FROM users;", conn)
    properties = pd.read_sql_query("SELECT * FROM properties;", conn)
    behavior = pd.read_sql_query("SELECT * FROM behavior;", conn)
    return users, properties, behavior

def preprocess_data(users, properties, behavior):
    """
    データの前処理を行う関数。
    """
    # データの欠損値処理
    users.fillna('', inplace=True)
    properties.fillna('', inplace=True)
    behavior.fillna('', inplace=True)
    
    # データ型の変換など必要な処理を追加
    # 例: 数値データの型変換
    properties['monthly_rent'] = pd.to_numeric(properties['monthly_rent'], errors='coerce').fillna(0)
    
    return users, properties, behavior

def main():
    conn = connect_db()
    users, properties, behavior = load_data(conn)
    users, properties, behavior = preprocess_data(users, properties, behavior)

if __name__ == '__main__':
    main()