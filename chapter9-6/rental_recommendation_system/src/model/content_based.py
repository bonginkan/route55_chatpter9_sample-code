# src/model/content_based.py

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

class ContentBasedModel:
    def __init__(self, users, properties):
        self.users = users
        self.properties = properties
        self.property_features = self.extract_features(properties)
        self.tfidf_matrix = self.compute_tfidf(self.property_features)

    def extract_features(self, properties):
        # 物件の特徴をテキストとして結合
        properties['combined_features'] = properties.apply(
            lambda row: f"{row['area']} {row['layout']} {row['equipment']} {row['features']}",
            axis=1
        )
        return properties

    def compute_tfidf(self, properties):
        # TF-IDFベクトルを計算
        self.tfidf_vectorizer = TfidfVectorizer(stop_words='english')
        tfidf_matrix = self.tfidf_vectorizer.fit_transform(properties['combined_features'])
        return tfidf_matrix

    def recommend(self, user_preferences, top_n=5):
        # ユーザーの希望条件をベクトル化
        user_tfidf = self.compute_user_tfidf(user_preferences)
        # コサイン類似度を計算
        cosine_similarities = linear_kernel(user_tfidf, self.tfidf_matrix).flatten()
        # 類似度の高い物件を選択
        related_docs_indices = cosine_similarities.argsort()[:-top_n-1:-1]
        # 推薦物件を取得
        recommendations = self.properties.iloc[related_docs_indices]
        return recommendations

    def compute_user_tfidf(self, user_preferences):
        # ユーザーの希望条件をTF-IDFベクトルに変換
        user_tfidf = self.tfidf_vectorizer.transform([user_preferences])
        return user_tfidf