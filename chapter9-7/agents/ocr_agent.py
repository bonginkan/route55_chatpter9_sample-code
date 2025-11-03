import base64
import requests
import os
import asyncio
from dotenv import load_dotenv

# .envファイルを読み込み
load_dotenv()

# 環境変数からAPIキーを取得
api_key = os.getenv("OPENAI_API_KEY")

# 画像をBase64エンコードする関数
def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

# 非同期でOpenAI APIを使って画像からテキストを抽出するOCR関数
async def perform_ocr_with_gpt4o(image_path):
    try:
        base64_image = encode_image(image_path)

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }

        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {
                    "role": "system",
                    "content": "あなたは名刺情報を抽出するエージェントです。"
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "この画像に含まれている名刺の情報をすべて抽出し、以下の形式で出力してください。"
                                "**氏名**: [氏名]\n"
                                "**会社名**: [会社名]\n"
                                "**役職**: [役職]\n"
                                "**電話番号**: [電話番号]\n"
                                "**メールアドレス**: [メールアドレス]\n"
                                "情報が不足している場合でも、できる限り抽出してください。"
                            )
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            "max_tokens": 300
        }

        response = await asyncio.to_thread(requests.post, "https://api.openai.com/v1/chat/completions", headers=headers, json=payload)

        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            print(f"Error: {response.status_code}, {response.text}")
            return None
    except Exception as e:
        print(f"OCR処理中にエラーが発生しました: {e}")
        return None