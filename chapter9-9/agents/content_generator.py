import os
import json
import logging
import hashlib
import asyncio
import google.generativeai as genai # type: ignore
from dotenv import load_dotenv # type: ignore
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type # type: ignore
import google.api_core.exceptions # type: ignore

# .envファイルから環境変数を読み込む
load_dotenv()

# ログ設定（INFOレベルでログを出力）
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Gemini APIキーの取得
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise EnvironmentError("GEMINI_API_KEYが環境変数に設定されていません。")

# キャッシュファイルのパスを定義
CACHE_FILE = "gemini_cache.json"

# Gemini APIの設定
genai.configure(api_key=GEMINI_API_KEY)

# Geminiモデルを扱うクラス
class GeminiModel:
    def __init__(self, model_name="gemini-1.5-pro", rate_limiter=None):
        """GeminiModelの初期化処理。APIのモデル名とレートリミッターを設定"""
        self.model = genai.GenerativeModel(model_name=model_name)  # モデルの初期化
        self.cache = self.load_cache()  # キャッシュの読み込み
        self.rate_limiter = rate_limiter  # レートリミッターを設定

    def load_cache(self):
        """キャッシュファイルからデータを読み込む"""
        if os.path.exists(CACHE_FILE):
            # キャッシュファイルが存在する場合、読み込んで返す
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}  # キャッシュがない場合は空の辞書を返す

    def save_cache(self):
        """キャッシュをファイルに保存する"""
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            # キャッシュデータをJSON形式で保存
            json.dump(self.cache, f, ensure_ascii=False, indent=2)

    # リトライ処理付きでコンテンツを生成する関数
    @retry(
        stop=stop_after_attempt(3),  # 3回までリトライ
        wait=wait_fixed(5),  # リトライの間に5秒待機
        retry=retry_if_exception_type((google.api_core.exceptions.ResourceExhausted, asyncio.TimeoutError))  # 特定のエラーに対してリトライ
    )
    async def generate_with_retry(self, prompt):
        """リトライ付きでGeminiモデルからコンテンツを生成する関数"""
        if self.rate_limiter:
            # レートリミッターが設定されている場合は、待機処理を行う
            await self.rate_limiter.wait()
        
        try:
            # コンテンツを非同期で生成
            response = await asyncio.to_thread(self.model.generate_content, prompt)
            return response
        except google.api_core.exceptions.ResourceExhausted as e:
            logger.error("クォータを超過しました。使用状況を確認し、後でもう一度お試しください。")
            raise  # クォータエラーはリトライ対象
        except Exception as e:
            logger.warning(f"エラーが発生しました: {e}。リトライします...")
            raise  # その他のエラーもリトライ対象

    # 提案書を生成する関数
    async def generate_proposal(self, customer_requirements, company_name):
        """顧客の要件と会社名に基づいて提案書を生成する"""
        prompt = f"顧客の要件: {customer_requirements}\n会社名: {company_name}\n提案書を生成してください。"
        return await self.generate(proposal=True, prompt=prompt)

    # 提案書やHTMLを生成する関数
    async def generate(self, proposal, prompt):
        """提案書またはHTMLを生成する"""
        cache_key = hashlib.md5(prompt.encode()).hexdigest()  # プロンプトのハッシュを生成してキャッシュキーにする
        if cache_key in self.cache:
            # キャッシュが存在する場合はキャッシュから結果を返す
            return self.cache[cache_key]

        try:
            # リトライ付きでコンテンツを生成
            response = await self.generate_with_retry(prompt)
            generated_text = response.text
            if not generated_text:
                raise ValueError("生成されたテキストが空です。")  # 生成結果が空ならエラー

            # 提案書の場合はテキストをクリーニング
            if proposal:
                cleaned_content = self.clean_text(generated_text)
            else:
                # HTMLの場合はHTMLを抽出
                cleaned_content = self.extract_html(generated_text)

            # キャッシュに保存して結果を返す
            self.cache[cache_key] = cleaned_content
            self.save_cache()
            return cleaned_content

        except Exception as e:
            logger.error(f"テキスト生成中にエラーが発生しました: {e}")
            raise  # エラー発生時はログに出力して再スロー

    def clean_text(self, text):
        """生成されたテキストをクリーンアップする"""
        return text.strip()  # 不要な空白を取り除く

    # HTMLを抽出する関数
    def extract_html(self, text):
        """生成されたコンテンツからHTMLを抽出する"""
        html_content = ""
        
        # HTMLの開始タグを見つけて内容を抽出
        html_start = text.find("<html")
        if html_start != -1:
            html_end = text.rfind("</html>") + 7
            html_content = text[html_start:html_end]
        
        # HTMLが見つからない場合、すべてをHTMLとして扱う
        if not html_content:
            html_content = f"<html><body>{text}</body></html>"
        
        # クリーンアップしたHTMLを返す
        return self.clean_html(html_content)

    def clean_html(self, html_content):
        """HTMLコンテンツをクリーンアップする"""
        return html_content.strip()  # 不要な空白を取り除く

# モデルの初期化関数
def initialize_model(rate_limiter=None):
    """GeminiModelを初期化する関数"""
    return GeminiModel(rate_limiter=rate_limiter)  # レートリミッターを渡してモデルを初期化