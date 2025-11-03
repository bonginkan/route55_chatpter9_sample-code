# src/model/model_manager.py

import re
import pandas as pd

class ModelManager:
    def __init__(self, users, properties, behavior, alpha=0.5):
        """
        モデルマネージャーの初期化。

        Args:
            users (pd.DataFrame): ユーザーデータ。
            properties (pd.DataFrame): 物件データ。
            behavior (pd.DataFrame): 行動データ。
            alpha (float, optional): ハイブリッドモデルの重み付け係数。デフォルトは0.5。
        """
        self.users = users
        self.properties = properties
        self.behavior = behavior
        self.alpha = alpha
        self.model = self.initialize_model()

    def initialize_model(self):
        """
        モデルの初期化を行います。

        Returns:
            HybridModel: 初期化されたハイブリッドモデル。
        """
        from .hybrid_model import HybridModel  # インポートをメソッド内に移動
        return HybridModel(self.users, self.properties, self.behavior, self.alpha)

    def train_models(self):
        """
        モデルのトレーニングを行います。
        """
        self.model.train()

    def get_recommendations(self, user_id=None, user_preferences=None, top_n=5):
        """
        ユーザーの希望条件に基づいて物件を推薦します。

        Args:
            user_id (int, optional): ユーザーのID。
            user_preferences (str, optional): ユーザーの希望条件を表す文字列。
            top_n (int, optional): 推薦する物件の数。

        Returns:
            pd.DataFrame: 推薦物件のデータフレーム。
        """
        if user_id is None and user_preferences is None:
            print("ユーザーIDまたはユーザーの希望条件を指定してください。")
            return pd.DataFrame()

        if user_id is None:
            # ユーザーIDが指定されていない場合、仮のユーザーIDを設定
            user_id = 0
            if user_id not in self.users['user_id'].unique():
                # 仮のユーザーを追加
                new_user = pd.DataFrame({
                    'user_id': [user_id],
                    'user_name': ['仮ユーザー'],
                    'age': [0],
                    'preferences': ['']
                })
                self.users = pd.concat([self.users, new_user], ignore_index=True)
                print(f"仮ユーザーID {user_id} を追加しました。")

        # モデルから推薦を取得
        recommendations = self.model.recommend(user_id, user_preferences, top_n=top_n)

        return recommendations

    def extract_max_rent(self, user_preferences):
        """
        ユーザーの希望条件から最大家賃を抽出します。

        Args:
            user_preferences (str): ユーザーの希望条件。

        Returns:
            int or None: 最大家賃。見つからない場合は None。
        """
        # 正規表現を修正して家賃情報を抽出
        match = re.search(r'(\d+)\s*万円', user_preferences)
        if match:
            return int(match.group(1)) * 10000  # 万円を円に変換
        return None

    def extract_area(self, user_preferences):
        """
        ユーザーの希望条件からエリアを抽出します。

        Args:
            user_preferences (str): ユーザーの希望条件。

        Returns:
            str or None: エリア名。見つからない場合は None。
        """
        # エリアリストを定義（例）
        areas = ["渋谷", "新宿", "池袋", "品川", "目黒", "恵比寿", "中野", "六本木", "代々木", "上野", "東京", "中目黒", "新橋", "銀座", "秋葉原", "代官山"]
        for area in areas:
            if area in user_preferences:
                return area
        return None