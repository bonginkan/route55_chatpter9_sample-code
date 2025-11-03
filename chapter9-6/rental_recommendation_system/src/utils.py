import os
import json
import pandas as pd  # データ操作用のライブラリ
import re
from transformers import GPT2TokenizerFast  # GPT2用のトークナイザ
import logging  # ロギング用ライブラリ

# 設定ファイルを読み込み、必要なAPIキーを取得する関数
def load_config(config_path):
    """
    設定ファイルを読み込み、環境変数からAPIキーを取得します。

    Args:
        config_path (str): 設定ファイルのパス。

    Returns:
        dict: 読み込まれた設定。
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)  # 設定ファイルをJSONとして読み込む
        logging.info(f"設定ファイルをロードしました: {config_path}")

        # 環境変数から API キーを取得し、設定に適用（セキュリティのため）
        config['api_keys']['llm'] = os.environ.get('LLM_API_KEY', config['api_keys'].get('llm', ''))
        config['api_keys']['langsmith'] = os.environ.get('LANGSMITH_API_KEY', config['api_keys'].get('langsmith', ''))

        # デバッグ: 'model' キーが存在するか確認
        if 'model' not in config:
            logging.error("設定ファイルに 'model' キーが存在しません。")
            raise KeyError("設定ファイルに 'model' キーが存在しません。")
        else:
            # 'model' キーが辞書であることを確認
            if not isinstance(config['model'], dict):
                logging.error("設定ファイルの 'model' キーが辞書形式ではありません。")
                raise TypeError("設定ファイルの 'model' キーが辞書形式ではありません。")
            # 'model' キーに 'name' サブキーが存在するか確認
            if 'name' not in config['model']:
                logging.error("設定ファイルの 'model' キーに 'name' キーが存在しません。")
                raise KeyError("設定ファイルの 'model' キーに 'name' キーが存在しません。")
            logging.debug(f"Model config: {config['model']}")

        return config  # 設定を返す
    except FileNotFoundError:
        logging.error(f"設定ファイルが見つかりません: {config_path}")
        raise  # ファイルが見つからない場合、例外を発生
    except json.JSONDecodeError as e:
        logging.error(f"設定ファイルの解析に失敗しました: {e}")
        raise  # JSONの解析エラーが発生した場合

# 推薦結果のデータフレームをフォーマットする関数
def format_recommendations(recommendations_df):
    """
    推薦結果のデータフレームをフォーマットします。

    Args:
        recommendations_df (pd.DataFrame): 推薦物件のデータフレーム。

    Returns:
        pd.DataFrame: フォーマットされた推薦物件のデータフレーム。
    """
    print("Recommendations DataFrame:", recommendations_df)  # デバッグ用の出力

    # 入力がデータフレームか確認
    if not isinstance(recommendations_df, pd.DataFrame):
        raise TypeError("Recommendations should be a pandas DataFrame")

    # 必要なカラムが存在するか確認
    required_columns = ['property_name', 'area', 'monthly_rent', 'layout', 'features']
    missing_columns = [col for col in required_columns if col not in recommendations_df.columns]

    if missing_columns:  # 欠けているカラムがある場合、エラーを発生
        raise KeyError(f"Missing columns in recommendations DataFrame: {missing_columns}")

    # データのクリーニングと整形
    recommendations_df['monthly_rent'] = recommendations_df['monthly_rent'].astype(float).fillna(0)  # 家賃をfloat型に変換
    recommendations_df['area'] = recommendations_df['area'].str.strip().fillna('不明')  # エリア情報のクリーニング
    recommendations_df['layout'] = recommendations_df['layout'].str.strip().fillna('不明')  # 間取り情報のクリーニング
    recommendations_df['features'] = recommendations_df['features'].str.strip().fillna('不明')  # 特徴情報のクリーニング

    formatted = recommendations_df[required_columns]  # 必要なカラムを選択してフォーマット
    print("Formatted Recommendations DataFrame:", formatted)  # デバッグ用の出力
    return formatted  # フォーマットされたデータフレームを返す

# ユーザー入力を前処理する関数
def preprocess_user_input(user_input):
    """
    ユーザー入力を前処理します。

    Args:
        user_input (str): ユーザーからの入力。

    Returns:
        str: 前処理後の入力。
    """
    return user_input.strip()  # 入力の前後の空白を削除して返す

# テキストのトークン数をカウントする関数
def count_tokens(text):
    """
    テキストのトークン数をカウントします。

    Args:
        text (str): 対象のテキスト。

    Returns:
        int: トークン数。
    """
    tokenizer = GPT2TokenizerFast.from_pretrained("gpt2")  # GPT2トークナイザをロード
    tokens = tokenizer.encode(text)  # テキストをトークン化
    return len(tokens)  # トークン数を返す

# プロンプトをキャッシュする関数
def cache_prompt():
    prompt_file = "agents/prompts/recommendation_prompt.txt"  # プロンプトファイルのパスを指定
    
    try:
        # プロンプトファイルを読み込む
        with open(prompt_file, "r", encoding="utf-8") as f:
            prompt = f.read()
    except FileNotFoundError:
        logging.error(f"プロンプトファイルが見つかりません: {prompt_file}")
        raise  # ファイルが見つからない場合、例外を発生

    cache_file = "data/prompt_cache.txt"  # キャッシュファイルのパスを指定
    # キャッシュファイルにプロンプトを書き出す
    with open(cache_file, "w", encoding="utf-8") as f:
        f.write(prompt)

    logging.info(f"プロンプトをキャッシュしました: {cache_file}")  # キャッシュ完了のログ出力