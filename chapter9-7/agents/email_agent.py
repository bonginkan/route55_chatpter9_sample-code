import os
from langsmith import Client
from dotenv import load_dotenv
import sys

# .envファイルの読み込み
load_dotenv()

# ルートディレクトリのパスを追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../')
from config import OPENAI_API_KEY, LANGSMITH_API_KEY  # config.pyからAPIキーを読み込み

def create_email_draft(template, card_info, sales_info):
    try:
        # テンプレートに変数を埋め込む
        email_content = template.format(
            client_name=card_info['name'],
            client_company=card_info['company'],
            sales_name=sales_info['sales_name'],
            sales_title=sales_info['sales_title'],
            sales_company=sales_info['sales_company'],
            meeting_date=sales_info['meeting_date']
        )
        return email_content
    except Exception as e:
        print(f"メール生成エラー: {e}")
        return None

async def init_email_agent():
    try:
        client = Client(api_key=LANGSMITH_API_KEY)
        return client
    except Exception as e:
        print(f"LangSmith初期化エラー: {e}")
        return None