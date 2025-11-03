天気情報取得アプリケーション

このプロジェクトは、Flaskを使用して、都道府県名に基づいて天気情報を取得するウェブアプリケーションです。
ユーザーが都道府県名を入力すると、天気情報API（Open Meteo API）を使用して、その地域の現在の気温を表示します。

また、OpenAIのEmbeddingsを利用して類似した都道府県名を検索する機能も備えています。

機能

	•	都道府県名に基づいた気温情報の取得: ユーザーが入力した都道府県名に対応する地域の気温情報をAPIを通じて取得します。
	•	OpenAI Embeddingsによる類似検索: OpenAIの埋め込みモデル text-embedding-3-large を使用し、
    ユーザーが入力した名前と類似する都道府県を検索します。この機能により、入力に多少の誤りがあっても適切な都道府県を特定できます。
	•	XMLファイルからの都道府県データ取得: 都道府県データは rag/prefectures.xml ファイルから読み込まれ、初回実行時にキャッシュされます。
    これにより、アプリケーションのパフォーマンスが向上します。

セットアップ手順

このプロジェクトを動作させるための手順を以下に示します。

python3 -m venv venv
source venv/bin/activate #Mac/Linux    
venv\Scripts\activate #Windows
pip install -r requirements.txt
python app.py
