from flask import Flask, render_template, request, jsonify
import xml.etree.ElementTree as ET
from langchain_community.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.schema import Document
from dotenv import load_dotenv
import os
import requests
from datetime import datetime
from flask_caching import Cache
import logging

# .envファイルの読み込み
load_dotenv()

app = Flask(__name__)

# ログの設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flaskキャッシュの設定
cache = Cache(app, config={'CACHE_TYPE': 'simple'})

# OpenAI Embeddingsの初期化
embeddings = OpenAIEmbeddings(model="text-embedding-3-large", api_key=os.getenv("OPENAI_API_KEY"))

# 都道府県データをXMLから取得する関数（初回のみ実行）
@cache.cached(timeout=600, key_prefix='prefecture_data')
def load_prefecture_data():
    tree = ET.parse('rag/prefectures.xml')
    root = tree.getroot()

    prefecture_data = []
    for prefecture in root.findall('Prefecture'):
        name = prefecture.find('Name').text
        description = f"{name}の首都は{prefecture.find('Capital').text}です。"
        latitude = prefecture.find('Latitude').text
        longitude = prefecture.find('Longitude').text

        prefecture_data.append({
            'name': name,
            'description': description,
            'latitude': latitude,
            'longitude': longitude
        })
    return prefecture_data

# 天気データをAPIから取得する関数
@cache.memoize(timeout=300)  # 5分キャッシュ
def get_weather_data(latitude, longitude):
    api_url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&hourly=temperature_2m&timezone=Asia/Tokyo"
    response = requests.get(api_url)
    if response.status_code == 200:
        return response.json()
    else:
        logger.error(f"API call failed: {response.status_code} {response.text}")
        raise Exception(f"API call failed: {response.status_code}")

# 現在の天気情報を取得する関数
def get_current_weather(weather_data):
    times = weather_data['hourly']['time']
    temperatures = weather_data['hourly']['temperature_2m']
    
    # 現在時刻に最も近い時間の気温を取得
    closest_time = min(times, key=lambda t: abs(datetime.fromisoformat(t) - datetime.now()))
    closest_index = times.index(closest_time)
    closest_temperature = temperatures[closest_index]

    return closest_temperature

# 都道府県名に基づいて緯度・経度を取得する関数
def get_prefecture_data(prefecture_name):
    prefecture_data = load_prefecture_data()
    for prefecture in prefecture_data:
        if prefecture_name in prefecture['name']:
            return prefecture['latitude'], prefecture['longitude']
    return None, None

# アプリケーションの初期化
prefecture_data = load_prefecture_data()

# Document形式でメタデータを含むデータを作成
documents = [Document(page_content=p["description"], metadata={"name": p["name"], "latitude": p["latitude"], "longitude": p["longitude"]}) for p in prefecture_data]

# 埋め込みの生成
faiss_index = FAISS.from_documents(documents, embeddings)

@app.route('/')
def index():
    return render_template('index.html')

# 天気データ取得エンドポイント
@app.route('/get_weather', methods=['POST'])
def get_weather():
    user_input = request.form['prefecture_name'].strip()
    
    try:
        latitude, longitude = get_prefecture_data(user_input)
        
        if latitude and longitude:
            # 同期的に天気情報を取得
            weather_data = get_weather_data(latitude, longitude)
            temperature = get_current_weather(weather_data)
            response = {
                'prefecture': user_input,
                'temperature': f"{temperature}°C"
            }
            return jsonify(response)
        else:
            return jsonify({'error': f"{user_input} のデータが見つかりませんでした。"})
    except Exception as e:
        logger.error(f"Processing error: {str(e)}")
        return jsonify({'error': f"処理に失敗しました: {str(e)}"})

if __name__ == '__main__':
    # ポート番号を5004に指定し、再読み込みを無効に設定
    app.run(debug=True, port=5004, use_reloader=False)