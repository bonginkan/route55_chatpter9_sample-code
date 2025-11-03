import os
import logging
import asyncio
import webbrowser
import time
from dotenv import load_dotenv  # type: ignore
import google.generativeai as genai  # type: ignore
from multi_agents_framework import MultiAgentManager
from agents.file_manager import get_file_path, save_html
from tqdm import tqdm  # type: ignore
from colorama import init, Fore, Style  # type: ignore

# Initialize colorama
init(autoreset=True)

# 環境変数の読み込み
load_dotenv()

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Gemini APIキーの取得と設定
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise EnvironmentError("GEMINI_API_KEYが環境変数に設定されていません。")
genai.configure(api_key=GEMINI_API_KEY)

# 定数の定義
SATISFACTION_THRESHOLD = 80
MAX_ITERATIONS = 3
RATE_LIMIT = 60
RAG_SAMPLE_HTML_PATH = "rag/sample.html"

class RateLimiter:
    def __init__(self, max_calls, period):
        self.max_calls = max_calls
        self.period = period
        self.calls = []

    async def wait(self):
        now = asyncio.get_event_loop().time()
        self.calls = [call for call in self.calls if now - call < self.period]
        if len(self.calls) >= self.max_calls:
            sleep_time = self.calls[0] + self.period - now
            await asyncio.sleep(sleep_time)
        self.calls.append(now)

async def main():
    rate_limiter = RateLimiter(RATE_LIMIT, 60)

    try:
        customer_requirements = get_customer_requirements()
        rag_examples = refer_rag_examples()

        manager = MultiAgentManager(max_iterations=MAX_ITERATIONS, satisfaction_threshold=SATISFACTION_THRESHOLD, rate_limiter=rate_limiter)
        project_id = "Sample Project"
        company_name = "ボンギンカン美容院"
        manager.add_project(project_id, customer_requirements, company_name, rag_examples)

        results = await manager.run_all()

        for project_id, (proposal, html_content) in results.items():
            if not await process_proposal(manager, project_id):
                continue
            await process_html(manager, project_id)
            # プロジェクトが承認されたら終了
            break

    except asyncio.CancelledError:
        logger.info("プログラムが中断されました。")
    except KeyboardInterrupt:
        logger.info("ユーザーによってプログラムが中断されました。")
    except Exception as e:
        logger.error(f"予期せぬエラーが発生しました: {e}")
        logger.exception("詳細なエラー情報:")
    finally:
        logger.info("プログラムを終了します。")

async def process_proposal(manager, project_id):
    """提案書を表示し、承認を取得する"""
    display_file_content(get_file_path(project_id, 'proposal'))
    proposal_approval = input(Fore.YELLOW + "提案書を承認しますか？ (yes/no): " + Style.RESET_ALL).lower()
    if proposal_approval != 'yes':
        logger.info(f"プロジェクト {project_id} の提案書が承認されませんでした。改善します。")
        manager.reset_project(project_id)
        return False
    return True

async def process_html(manager, project_id):
    """HTMLを表示し、承認を取得する"""
    while True:
        display_file_content(get_file_path(project_id, 'html'))
        open_in_browser(get_file_path(project_id, 'html'))

        print(Fore.CYAN + "\nブラウザでHTMLファイルを確認してください。" + Style.RESET_ALL)
        html_approval = input(Fore.YELLOW + "HTMLを承認しますか？ (yes/no): " + Style.RESET_ALL).lower()
        if html_approval == 'yes':
            logger.info(f"プロジェクト {project_id} が承認されました。")
            return
        else:
            logger.info(f"プロジェクト {project_id} のHTMLが承認されませんでした。改善します。")
            await manager.improve_html(project_id)

def get_customer_requirements():
    """顧客の要望を取得"""
    requirements = []
    print(Fore.CYAN + "顧客の要望を入力してください。終了するには 'done' と入力してください。" + Style.RESET_ALL)
    while True:
        requirement = input(Fore.YELLOW + f"顧客の要望 #{len(requirements) + 1}: " + Style.RESET_ALL)
        if requirement.lower() == 'done':
            break
        requirements.append(requirement)
    return ', '.join(requirements)

def refer_rag_examples():
    """RAG (Retrieval-Augmented Generation) の例を参照"""
    logger.info("sample.html を参考にしています。")
    try:
        with open(RAG_SAMPLE_HTML_PATH, 'r', encoding='utf-8') as file:
            return file.read()
    except FileNotFoundError as e:
        logger.warning(f"RAGサンプルファイルが見つかりません: {e.filename}")
        return ""
    except Exception as e:
        logger.error(f"RAGサンプルファイルの読み込み中にエラーが発生しました: {e}")
        return ""

def open_in_browser(filepath):
    """ファイルをデフォルトのブラウザで開く"""
    if os.path.exists(filepath):
        file_url = 'file://' + os.path.abspath(filepath)
        try:
            webbrowser.open(file_url, new=2)
            logger.info(f"ブラウザで開きました: {file_url}")
        except Exception as e:
            logger.error(f"ブラウザでファイルを開く際にエラーが発生しました: {e}")
    else:
        logger.warning(f"ファイルが見つかりません: {filepath}")

def display_file_content(filepath):
    """ファイルの内容を1行ずつ表示"""
    if os.path.exists(filepath):
        print(Fore.CYAN + f"\n--- {os.path.basename(filepath)} の内容 ---" + Style.RESET_ALL)
        with open(filepath, 'r', encoding='utf-8') as file:
            for line in file:
                print(Fore.GREEN + line.strip() + Style.RESET_ALL if "<" in line and ">" in line else line.strip())
                time.sleep(0.05)
        print(Fore.CYAN + "\n--- ファイルの終わり ---\n" + Style.RESET_ALL)
    else:
        logger.warning(f"ファイルが見つかりません: {filepath}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("ユーザーによってプログラムが中断されました。")
    except Exception as e:
        logger.error(f"予期せぬエラーが発生しました: {e}")
        logger.exception("詳細なエラー情報:")
    finally:
        logger.info("プログラムを終了します。")