import logging
from langchain.prompts import PromptTemplate  # langchain のプロンプトテンプレートをインポート
from langchain_openai import ChatOpenAI  # OpenAI のチャットモデルをインポート
from langchain.chains import LLMChain  # LLM チェーンをインポート
from langchain_community.cache import SQLiteCache  # SQLiteCache を langchain_community からインポート
import langchain
import os  # 環境変数の操作用ライブラリ

# エージェントクラスの定義
class Agent:
    def __init__(self, name, config, langsmith_integration=None):
        self.name = name  # エージェントの名前を設定
        self.config = config  # エージェントの設定を保存
        self.langsmith_integration = langsmith_integration  # LangSmith の統合を保存（オプション）

        # 環境変数から API キーを取得し、エージェント設定からモデル名を取得
        api_key = os.getenv("OPENAI_API_KEY")  # 環境変数から OpenAI API キーを取得
        if "model" not in self.config or "name" not in self.config["model"]:
            raise KeyError("設定ファイルのエージェント設定に 'model' キーまたは 'model.name' キーが存在しません。")
        model_name = self.config["model"]["name"]  # 設定からモデル名を取得

        # API キーが設定されていない場合にエラーを発生させる
        if not api_key:
            raise ValueError("環境変数 OPENAI_API_KEY が設定されていません。")

        # OpenAI のチャットモデルを初期化
        self.llm = ChatOpenAI(openai_api_key=api_key, model_name=model_name)

        # LangChain のキャッシュを SQLite に設定
        langchain.llm_cache = SQLiteCache(database_path='data/langchain_cache.db')

        # 静的プロンプト（共通部分）を読み込む
        self.static_prompt = self.load_prompt('agents/prompts/common_static_prompt.txt')

        # プロンプトテンプレートの設定
        self.setup_prompt_templates()

    # プロンプトファイルを読み込む関数
    def load_prompt(self, file_path):
        try:
            # 指定されたファイルからプロンプトを読み込む
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            # ファイルが見つからない場合、デフォルトプロンプトを返す
            logging.warning(f"プロンプトファイル {file_path} が見つかりません。デフォルトプロンプトを使用します。")
            return "デフォルトプロンプト: {input_variables}"

    # エージェントのプロンプトテンプレートを設定する関数
    def setup_prompt_templates(self):
        # 設定ファイルからエージェント固有のプロンプトを取得
        agent_prompts = self.config.get("prompts", {})

        # プロファイリング用プロンプトテンプレートの設定
        profiling_prompt_path = agent_prompts.get("profiling", "agents/prompts/profiling_prompt.txt")
        profiling_dynamic = self.load_prompt(profiling_prompt_path)
        profiling_prompt = self.static_prompt + profiling_dynamic  # 静的プロンプトと動的プロンプトを結合
        profiling_template = PromptTemplate(
            input_variables=["user_input"],  # ユーザー入力を変数として使用
            template=profiling_prompt  # プロンプトテンプレートを設定
        )

        # 推薦用プロンプトテンプレートの設定
        recommendation_prompt_path = agent_prompts.get("recommendation", "agents/prompts/recommendation_prompt.txt")
        recommendation_dynamic = self.load_prompt(recommendation_prompt_path)
        recommendation_prompt = self.static_prompt + recommendation_dynamic  # 静的プロンプトと動的プロンプトを結合
        recommendation_template = PromptTemplate(
            input_variables=["recommendations"],  # 推薦結果を変数として使用
            template=recommendation_prompt  # プロンプトテンプレートを設定
        )

        # プロファイリングチェーンの作成
        self.profiling_chain = LLMChain(
            llm=self.llm,  # OpenAI のチャットモデルを使用
            prompt=profiling_template,  # プロファイリング用のプロンプトテンプレート
            verbose=False  # チェーンの詳細出力を無効化
        )

        # 推薦チェーンの作成
        self.recommendation_chain = LLMChain(
            llm=self.llm,  # OpenAI のチャットモデルを使用
            prompt=recommendation_template,  # 推薦用のプロンプトテンプレート
            verbose=False  # チェーンの詳細出力を無効化
        )

    # エージェントがタスクを実行するメソッド
    def perform_task(self, task, user_input, model_manager):
        if task == 'profile':  # プロファイリングタスクの場合
            try:
                # ユーザー入力に基づいてプロファイリングを実行
                user_preferences = self.profiling_chain.run(user_input=user_input)

                # LangSmith にタスク成功を記録（オプション）
                if self.langsmith_integration:
                    self.langsmith_integration.log_agent_performance(
                        agent_name=self.name,
                        task='profile',
                        success=True,
                        details={
                            'user_input': user_input,
                            'user_preferences': user_preferences
                        }
                    )
                return user_preferences  # プロファイリング結果を返す
            except Exception as e:
                # LangSmith にタスク失敗を記録（オプション）
                if self.langsmith_integration:
                    self.langsmith_integration.log_agent_performance(
                        agent_name=self.name,
                        task='profile',
                        success=False,
                        details={'error': str(e)}
                    )
                logging.error(f"プロファイリングに失敗しました: {e}")
                return "プロファイリングに失敗しました。"  # エラー時のメッセージを返す
        elif task == 'recommend':  # 推薦タスクの場合
            try:
                # ユーザーの希望条件に基づいて推薦を実行
                recommendations_df = model_manager.get_recommendations(user_preferences=user_input)

                # 推薦結果を文字列に変換
                recommendations_text = recommendations_df.to_csv(index=False)

                # 推薦結果をフォーマット
                formatted_recommendations = self.recommendation_chain.run(recommendations=recommendations_text)

                # LangSmith にタスク成功を記録（オプション）
                if self.langsmith_integration:
                    self.langsmith_integration.log_agent_performance(
                        agent_name=self.name,
                        task='recommend',
                        success=True,
                        details={
                            'user_preferences': user_input,
                            'recommendations': formatted_recommendations
                        }
                    )
                return formatted_recommendations  # 推薦結果を返す
            except Exception as e:
                # LangSmith にタスク失敗を記録（オプション）
                if self.langsmith_integration:
                    self.langsmith_integration.log_agent_performance(
                        agent_name=self.name,
                        task='recommend',
                        success=False,
                        details={'error': str(e)}
                    )
                logging.error(f"推薦に失敗しました: {e}")
                return "推薦に失敗しました。"  # エラー時のメッセージを返す
        else:
            logging.warning(f"未対応のタスクが要求されました: {task}")
            return "未対応のタスクです。"  # 未対応のタスクの場合のメッセージを返す