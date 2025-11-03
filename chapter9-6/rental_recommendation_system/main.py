import os
import logging
import warnings
import argparse
from dotenv import load_dotenv

# すべての警告を非表示にする
warnings.filterwarnings("ignore", category=DeprecationWarning)

# 環境変数をロードする（.env ファイルなど）
if not load_dotenv():
    logging.warning(".env ファイルが見つかりませんでした。環境変数が正しく設定されていることを確認してください。")

# LangChain の非推奨警告を非表示にする
import langchain
langchain.verbose = False

# 必要なモジュールをインポートする
from src.data_preprocessing import main as data_preprocessing_main, load_data
from src.model.model_manager import ModelManager
from agents.agents_manager import AgentsManager
from src.utils import load_config, cache_prompt
from src.database import get_connection
from src.rag import RAGRetriever
from langchain_community.cache import SQLiteCache
import shutil

# ロギングの設定（ターミナル出力を有効化）
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# コマンドライン引数を処理するための関数
def parse_arguments():
    parser = argparse.ArgumentParser(description='Rental Recommendation System')
    parser.add_argument('--reset', action='store_true', help='データベースとキャッシュをリセットします')
    return parser.parse_args()

# キャッシュをクリアする関数
def clear_cache():
    cache_db_path = 'data/langchain_cache.db'
    if os.path.exists(cache_db_path):
        os.remove(cache_db_path)
        logger.info("LangChainキャッシュをクリアしました。")

    faiss_index_path = 'data/improved_faiss_index'
    if os.path.exists(faiss_index_path):
        shutil.rmtree(faiss_index_path)
        logger.info("FAISSベクターストアをクリアしました。")

# メイン関数の定義
def main():
    try:
        # コマンドライン引数を処理
        args = parse_arguments()

        # 設定ファイルを読み込む
        config = load_config('config/config.json')
        logger.info("設定ファイルを読み込みました。")

        # 環境変数の確認
        if not os.getenv("OPENAI_API_KEY"):
            logger.error("OPENAI_API_KEYが設定されていません。")
            return

        # --reset フラグが指定された場合、キャッシュとデータベースをリセットする
        if args.reset:
            logger.info("--reset フラグが指定されました。データベースとキャッシュをリセットします。")
            clear_cache()
            initialize_database(reset=True)
        else:
            initialize_database()

        # LangChainのキャッシュを設定する
        langchain_llm_cache = SQLiteCache(database_path='data/langchain_cache.db')
        logger.info("LangChainのキャッシュを設定しました。")

        # データ前処理を実行する
        data_preprocessing_main()
        logger.info("データの前処理が完了しました。")

        # データベース接続を確立する
        try:
            conn = get_connection()
            logger.info("データベースに接続しました。")
        except Exception as e:
            logger.exception("データベース接続に失敗しました: %s", str(e))
            return

        # RAGキャッシュを生成またはロードする
        try:
            rag_retriever = RAGRetriever(config, conn)
            logger.info("RAGキャッシュを生成またはロードしました。")
        except Exception as e:
            logger.exception("RAGRetrieverの初期化に失敗しました: %s", str(e))
            return

        # データを読み込む
        users, properties, behavior = load_data(conn)
        logger.info("データを読み込みました。")

        # モデルマネージャーを初期化してトレーニングを実行する
        model_manager = ModelManager(users, properties, behavior)
        model_manager.train_models()
        logger.info("モデルのトレーニングが完了しました。")

        # エージェントマネージャーを初期化する
        agents_manager = AgentsManager(config_path='config/config.json')
        logger.info("エージェントマネージャーを初期化しました。")

        # プロンプトをキャッシュする
        cache_prompt()
        logger.info("プロンプトをキャッシュしました。")

        # Flask アプリケーションを作成して実行する
        from src.ui.app import create_app
        app = create_app(model_manager, agents_manager, rag_retriever)
        logger.info("Flaskアプリケーションを起動します。")
        
        # ローカルホストのURLを表示する
        print(f" * Local:   http://127.0.0.1:5007/")
        app.run(host='0.0.0.0', port=5007)
    except Exception as e:
        # 例外が発生した場合は、エラーログを記録する
        logger.exception("main() 関数でエラーが発生しました: %s", str(e))

# データベースの初期化を行う関数
def initialize_database(reset=False):
    try:
        # データベース接続を確立する
        conn = get_connection()

        if reset:
            logger.info("データベースのリセットを実行中...")
            # テーブル削除のSQLスクリプトを実行する
            conn.executescript("""
                DROP TABLE IF EXISTS users;
                DROP TABLE IF EXISTS properties;
                DROP TABLE IF EXISTS behavior;
            """)
            logger.info("既存のテーブルを削除しました。")

        # テーブル作成のためのSQLスクリプトを実行する（初回のみ）
        if os.path.exists('data/scripts/create_tables.sql'):
            with open('data/scripts/create_tables.sql', 'r', encoding='utf-8') as f:
                create_tables_sql = f.read()
            conn.executescript(create_tables_sql)
            logger.info("新しいテーブルを作成しました。")
        else:
            logger.warning("create_tables.sql が存在しません。")

        # データ挿入のためのSQLスクリプトを実行する（初回のみ）
        for script_name in ['insert_users.sql', 'insert_properties.sql', 'insert_behavior.sql']:
            script_path = os.path.join('data', 'scripts', script_name)
            if os.path.exists(script_path):
                with open(script_path, 'r', encoding='utf-8') as f:
                    insert_sql = f.read()
                conn.executescript(insert_sql)
                logger.info(f"{script_name} によるデータ挿入が完了しました。")
            else:
                # スクリプトが存在しない場合はスキップする
                logger.info(f"{script_name} が存在しません。スキップします。")

        # データベース接続を閉じる
        conn.close()
        logger.info("データベースの初期化が完了しました。")
    except Exception as e:
        # 例外が発生した場合は、エラーログを記録する
        logger.exception("initialize_database() 関数でエラーが発生しました: %s", str(e))

# スクリプトが直接実行された場合、メイン関数を呼び出す
if __name__ == '__main__':
    main()