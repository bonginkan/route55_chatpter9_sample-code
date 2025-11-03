# src/model/hybrid_model.py

import numpy as np
import pandas as pd
from .collaborative_filtering import CollaborativeFilteringModel
from .content_based import ContentBasedModel

class HybridModel:
    def __init__(self, users, properties, behavior, alpha=0.5):
        """
        ハイブリッドモデルの初期化。

        Args:
            users (pd.DataFrame): ユーザーデータ。
            properties (pd.DataFrame): 物件データ。
            behavior (pd.DataFrame): 行動データ。
            alpha (float, optional): ハイブリッドの重み付け係数。デフォルトは0.5。
        """
        self.users = users
        self.properties = properties
        self.behavior = behavior
        self.alpha = alpha
        self.content_based = ContentBasedModel(self.users, self.properties)
        self.collaborative_filtering = CollaborativeFilteringModel(self.users, self.behavior)

    def train(self):
        """
        ハイブリッドモデルのトレーニングを実行します。
        """
        try:
            # コンテンツベースのモデルは既に TF-IDF 行列を計算済み
            self.collaborative_filtering.train()
        except Exception as e:
            print(f"HybridModelのトレーニング中にエラーが発生しました: {e}")

    def recommend(self, user_id, user_preferences, top_n=5):
        """
        特定のユーザーに対する物件を推薦します。

        Args:
            user_id (int): ユーザーのID。
            user_preferences (str): ユーザーの希望条件。
            top_n (int): 推薦する物件の数。

        Returns:
            pd.DataFrame: 推薦物件のデータフレーム。
        """
        # コンテンツベースの推薦結果
        cb_recommendations = self.content_based.recommend(user_preferences, top_n=top_n*2)
        cb_scores = pd.Series(np.linspace(1, 0.5, len(cb_recommendations)), index=cb_recommendations['property_id'])

        # 協調フィルタリングの推薦結果
        cf_recommendations = self.collaborative_filtering.recommend(user_id, top_n=top_n*2)
        cf_scores = pd.Series(np.linspace(1, 0.5, len(cf_recommendations)), index=cf_recommendations)

        # スコアの統合
        combined_scores = cb_scores.mul(self.alpha).add(cf_scores.mul(1 - self.alpha), fill_value=0)

        # スコアの高い順に並べ替え
        combined_scores = combined_scores.sort_values(ascending=False)

        # 上位N件を取得
        top_properties = combined_scores.head(top_n).index.tolist()

        # 推薦物件のデータフレームを作成
        recommended_properties = self.properties[self.properties['property_id'].isin(top_properties)]

        # 推薦結果をスコア順に並べ替え
        recommended_properties = recommended_properties.set_index('property_id').loc[top_properties].reset_index()

        return recommended_properties