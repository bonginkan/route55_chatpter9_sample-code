# agents/agents_manager.py

import logging
from agents.agent import Agent  # エージェントクラスをインポート
from src.utils import load_config  # load_config 関数をインポート

# エージェントを管理するクラス
class AgentsManager:
    def __init__(self, config_path):
        # 設定ファイルを読み込んで、クラス内で保持
        self.config = load_config(config_path)
        logging.debug(f"Loaded config: {self.config}")  # 設定を読み込んだことをデバッグ出力
        self.agents = []  # エージェントのリストを初期化
        self.initialize_agents()  # エージェントを初期化するメソッドを呼び出し

    # エージェントを初期化するメソッド
    def initialize_agents(self):
        agent_configs = self.config.get("agents", [])  # 設定ファイルからエージェント設定を取得
        for agent_conf in agent_configs:
            # 各エージェント設定を元にエージェントを作成
            agent = Agent(
                name=agent_conf["name"],  # エージェント名を設定
                config=agent_conf["config"],  # エージェントの設定を渡す
                langsmith_integration=agent_conf.get("langsmith_integration")  # 設定があればlangsmith統合を使用
            )
            self.agents.append(agent)  # エージェントをリストに追加
            logging.info(f"エージェント {agent.name} を初期化しました。")  # エージェントが初期化されたことをログに出力

    # 指定されたエージェントでタスクを実行するメソッド
    def perform_task_with_agent(self, agent_name, task, user_input, model_manager):
        for agent in self.agents:  # エージェントのリストをループ
            if agent.name == agent_name:  # エージェント名が一致した場合
                return agent.perform_task(task, user_input, model_manager)  # エージェントのperform_taskメソッドを呼び出し
        logging.warning(f"エージェント {agent_name} が見つかりません。")  # 指定されたエージェントが見つからなかった場合の警告
        return f"エージェント {agent_name} が見つかりません。"  # エラーメッセージを返す