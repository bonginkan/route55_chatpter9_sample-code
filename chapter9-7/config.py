from dotenv import load_dotenv
import os

# .envファイルから環境変数をロード
load_dotenv()

# APIキーの設定
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
LANGSMITH_API_KEY = os.getenv('LANGSMITH_API_KEY')
