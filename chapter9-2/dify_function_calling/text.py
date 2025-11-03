import os
import logging
import asyncio
import aiohttp
from dotenv import load_dotenv

# 環境変数を読み込む
load_dotenv()

# ロギングの設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 環境変数からAPIキーを取得
dify_api_key = os.getenv('DIFY_API_KEY')
if not dify_api_key:
    logger.error("DIFY_API_KEYが設定されていません。")
    exit(1)

async def fetch_dify_api(session, url):
    try:
        api_url = "https://api.dify.ai/v1/workflows/run"
        headers = {
            'Authorization': f'Bearer {dify_api_key}',
            'Content-Type': 'application/json',
        }
        payload = {
            "inputs": {"URL": url},
            "response_mode": "blocking",
            "user": "unique_user_id"
        }

        async with session.post(api_url, headers=headers, json=payload) as response:
            response.raise_for_status()
            result = await response.json()

            if not result:
                logger.error("Dify APIからのレスポンスがNoneです。")
                return "Dify APIからのレスポンスがありませんでした。"
            
            return extract_text_output(result)
    except aiohttp.ClientError as e:
        logger.error(f"HTTPエラーが発生しました: {str(e)}")
        return {'error': f"HTTPエラーが発生しました: {str(e)}"}
    except Exception as e:
        logger.error(f"Dify APIの処理中にエラーが発生しました (URL: {url}): {str(e)}")
        return {'error': str(e)}

def extract_text_output(result):
    try:
        if not isinstance(result, dict):
            logger.error("Dify APIからのデータが期待された形式ではありません。")
            return "Dify APIからのデータが期待された形式ではありません。"

        # 'data' フィールドがあるか確認し、さらに 'outputs' の 'text' を確認
        if 'data' in result and 'outputs' in result['data'] and 'text' in result['data']['outputs']:
            return result['data']['outputs']['text']
        else:
            logger.error("期待するフォーマットのデータが見つかりませんでした。")
            return "期待するフォーマットのデータが見つかりませんでした。"
    except Exception as e:
        logger.error(f"テキスト出力の抽出中にエラーが発生しました: {e}")
        return f"エラー: {str(e)}"

async def analyze_url(url):
    async with aiohttp.ClientSession() as session:
        result = await fetch_dify_api(session, url)
        return result

async def typewriter_effect(text):
    for char in text:
        print(char, end='', flush=True)
        await asyncio.sleep(0.005)  # 0.005秒ごとに1文字出力
    print()  # 最後に改行

async def analyze_urls(urls):
    for url in urls:
        print(f"解析中のURL: {url}")
        result = await analyze_url(url)
        print("解析結果:")
        await typewriter_effect(result)

def main():
    print("解析するURLを改行で区切って入力してください（終了するには 'START' と入力してください）:")
    urls = []
    while True:
        line = input()
        if line.strip().upper() == 'START':
            break
        urls.append(line)
    
    if not urls:
        print("URLが入力されていません。")
        return

    asyncio.run(analyze_urls(urls))

if __name__ == "__main__":
    main()