import sqlite3
import asyncio

async def save_business_card_to_db(card_info):
    def db_operation():
        try:
            conn = sqlite3.connect('data/business_cards.db')
            cursor = conn.cursor()

            # テーブルを再作成（既存のテーブルがある場合は削除）
            cursor.execute('DROP TABLE IF EXISTS business_cards')
            cursor.execute('''CREATE TABLE business_cards 
                              (id INTEGER PRIMARY KEY, name TEXT, company TEXT, position TEXT, phone TEXT, email TEXT)''')
            
            # データベースに名刺情報を挿入
            cursor.execute("INSERT INTO business_cards (name, company, position, phone, email) VALUES (?, ?, ?, ?, ?)",
                           (card_info['name'], card_info['company'], card_info['position'], card_info['phone'], card_info['email']))
            conn.commit()
            conn.close()
            print("データベースへの保存が成功しました")
        except Exception as e:
            print(f"データベースへの保存中にエラーが発生しました: {e}")

    await asyncio.to_thread(db_operation)