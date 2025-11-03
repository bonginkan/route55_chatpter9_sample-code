# src/model/collaborative_filtering.py

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

class CollaborativeFilteringModel:
    def __init__(self, users, behavior):
        """
        協調フィルタリングモデルの初期化。

        Args:
            users (pd.DataFrame): ユーザーデータ。
            behavior (pd.DataFrame): 行動データ。
        """
        self.users = users
        self.behavior = behavior
        self.user_item_matrix = None
        self.user_similarity = None

    def train(self):
        """
        協調フィルタリングモデルのトレーニングを実行します。
        """
        try:
            self._train_model()
        except Exception as e:
            print(f"CollaborativeFilteringModelのトレーニング中にエラーが発生しました: {e}")

    def _train_model(self):
        """
        実際のトレーニングロジックを実装するプライベートメソッド。
        """
        # 行動データに 'interaction' 列が存在しない場合、作成します
        if 'interaction' not in self.behavior.columns:
            self.behavior['interaction'] = 1  # 仮の値として1を設定

        # ユーザー×物件の行動マトリックスを作成
        self.user_item_matrix = self.behavior.pivot_table(
            index='user_id', columns='property_id', values='interaction', fill_value=0
        )

        # ユーザー間のコサイン類似度を計算
        self.user_similarity = pd.DataFrame(
            cosine_similarity(self.user_item_matrix),
            index=self.user_item_matrix.index,
            columns=self.user_item_matrix.index
        )

    def recommend(self, user_id, top_n=5):
        """
        特定のユーザーに対する物件を推薦します。

        Args:
            user_id (int): ユーザーのID。
            top_n (int): 推薦する物件の数。

        Returns:
            list: 推薦物件のIDリスト。
        """
        if self.user_similarity is None:
            print("CollaborativeFilteringModelがトレーニングされていません。")
            return []

        if user_id not in self.user_similarity.index:
            print(f"ユーザーID {user_id} が見つかりません。")
            return []

        # 類似ユーザーを取得
        sim_users = self.user_similarity[user_id].sort_values(ascending=False).drop(user_id)
        top_users = sim_users.index

        # 類似ユーザーの行動データを取得
        sim_user_behaviors = self.user_item_matrix.loc[top_users]

        # 推薦スコアを計算
        scores = sim_user_behaviors.T.dot(sim_users[top_users])
        scores = scores[~self.user_item_matrix.loc[user_id].astype(bool)]

        # スコアの高い物件を推薦
        recommended_properties = scores.sort_values(ascending=False).head(top_n).index.tolist()

        return recommended_properties