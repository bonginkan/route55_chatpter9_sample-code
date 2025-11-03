#営業メール自動送付Agent
1.	OCR（光学文字認識）: OpenAI APIを使用して画像からテキストを抽出します。	
2.	データベース保存: 抽出したデータ（例：名前、会社名など）をSQLiteデータベースに保存します。
3.	メール生成: 抽出した情報を基にテンプレート(templates/mail_template.txt)を使用してメールを生成します。
4.  名刺はdataにあるもの全てに対して実行されます。

#プロジェクト構成
.
├── __pycache__
│   └── config.cpython-312.pyc
├── agents
│   ├── __pycache__
│   │   ├── db_agent.cpython-312.pyc
│   │   ├── email_agent.cpython-312.pyc
│   │   └── ocr_agent.cpython-312.pyc
│   ├── db_agent.py
│   ├── email_agent.py
│   └── ocr_agent.py
├── config.py
├── data
│   ├── business_cards.db
│   ├── sample1.png
│   ├── sample2.png
│   └── sample3.png
├── logs
├── main.py
├── readme.md
├── requirements.txt
└── templates
    └── mail_template.txt

7 directories, 16 files

# 実行方法

1. 必要なライブラリをインストールします。
```
pip install -r requirements.txt
```

2. プロジェクト全体を実行します。

```
python main.py
```