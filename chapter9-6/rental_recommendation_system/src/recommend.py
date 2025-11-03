# src/recommend.py

from src.model.model_manager import ModelManager
from src.utils import load_config
from src.database import get_connection
from src.data_preprocessing import load_data

def recommend_properties(user_id=None, user_preferences=None, config_path='config/config.json'):
    config = load_config(config_path)
    
    # データベース接続の確立
    conn = get_connection()
    
    # データの読み込み
    users, properties, behavior = load_data(conn)
    
    # モデルマネージャーの初期化とトレーニング
    model_manager = ModelManager(users, properties, behavior)
    model_manager.train_models()
    
    # 推薦の取得
    recommendations = model_manager.get_recommendations(user_id=user_id, user_preferences=user_preferences)
    
    # デバッグ: 推薦結果を出力
    print("Raw Recommendations:", recommendations)
    
    # 推薦結果をリストに変換
    recommendations_list = [str(rec) for rec in recommendations]
    
    # デバッグ: 推薦結果リストを出力
    print("Recommendations List:", recommendations_list)
    
    return recommendations_list