import asyncio
import google.generativeai as genai  # type: ignore
import re
import logging
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_fixed  # type: ignore

class QualityChecker:
    def __init__(self, model_name="gemini-1.5-pro", rate_limiter=None):
        """QualityCheckerを指定されたGeminiモデルで初期化する"""
        self.model = genai.GenerativeModel(model_name=model_name)  # 指定されたGeminiモデルで初期化
        self.rate_limiter = rate_limiter  # レートリミッター（API制限用）を設定
        self.previous_feedback = {}  # プロジェクトごとのフィードバックを保持する辞書

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(5), retry=retry_if_exception_type(Exception))
    async def generate_with_retry(self, prompt):
        """リトライ機能付きでコンテンツを生成する関数"""
        if self.rate_limiter:
            await self.rate_limiter.wait()  # レート制限に基づいて待機
        
        try:
            return await asyncio.to_thread(self.model.generate_content, prompt)  # 非同期にモデルを実行
        except asyncio.CancelledError:
            logging.info("コンテンツ生成が中断されました。")
            raise  # 中断エラーが発生した場合、エラーメッセージを記録
        except Exception as e:
            logging.error(f"コンテンツ生成中にエラーが発生しました: {e}")
            raise  # その他のエラーの場合、エラーログを出力しリトライ

    async def evaluate_proposal(self, proposal, project_id):
        """提案書の品質をGeminiモデルを使用して評価する"""
        prompt = f"""以下の提案書の品質を0から100の範囲で評価してください。評価基準は明確さ、詳細さ、顧客ニーズへの適合性です。
        必ず「評価スコア: [数値]」の形式で評価スコアを含めてください。

        また、以下の点についても評価し、コメントしてください：
        1. 提案書の構成
        2. 顧客ニーズへの対応
        3. 具体的な実現方法の説明
        4. ユニークな提案や付加価値

        提案書:
        {proposal}"""

        if project_id in self.previous_feedback:
            prompt += f"\n\n前回のフィードバック:\n{self.previous_feedback[project_id]}\n\n上記のフィードバックがどの程度反映されているかも評価に含めてください。"

        response = await self.generate_with_retry(prompt)
        response_text = response.text.strip()  # 応答テキストを取得
        logging.info(f"提案書評価のための生成された応答: {response_text}")

        score = self.extract_score(response_text)
        
        if project_id in self.previous_feedback:
            score += self.adjust_score_based_on_feedback(response_text, project_id)

        score = max(0, min(score, 100))  # スコアを0-100の範囲に制限
        self.previous_feedback[project_id] = response_text  # フィードバックを保存
        return score, response_text

    async def evaluate_html(self, html_content, project_id):
        """生成されたHTMLの品質を評価する"""
        prompt = f"""以下のHTMLの品質を0から100の範囲で評価してください。評価基準は構造、セマンティクス、アクセシビリティです。
        必ず「評価スコア: [数値]」の形式で評価スコアを含めてください。

        また、以下の点についても評価し、コメントしてください：
        1. HTMLの構造と意味論的な正確さ
        2. アクセシビリティへの配慮
        3. コンテンツの適切な配置と構成
        4. メタデータとSEO対策
        5. インラインスタイルの使用（可能な限り避けるべき）

        HTML:
        {html_content}"""

        if project_id in self.previous_feedback:
            prompt += f"\n\n前回のフィードバック:\n{self.previous_feedback[project_id]}\n\n上記のフィードバックがどの程度反映されているかも評価に含めてください。"

        response = await self.generate_with_retry(prompt)
        response_text = response.text.strip()  # 応答テキストを取得
        logging.info(f"HTML評価のための生成された応答: {response_text}")

        score = self.extract_score(response_text)
        
        if project_id in self.previous_feedback:
            score += self.adjust_score_based_on_feedback(response_text, project_id)

        score = max(0, min(score, 100))  # スコアを0-100の範囲に制限
        self.previous_feedback[project_id] = response_text  # フィードバックを保存
        return score, response_text

    def extract_score(self, response_text):
        """応答からスコアを抽出する"""
        score_match = re.search(r'評価スコア:\s*(\d+)', response_text)
        if score_match:
            return int(score_match.group(1))  # 評価スコアが見つかればそれを使用
        else:
            numbers = re.findall(r'\d+', response_text)
            if numbers:
                return int(numbers[0])  # 最初の数値をスコアとみなす
            logging.warning(f"評価スコアが見つかりません。デフォルトスコア50を使用します。応答: {response_text}")
            return 50  # デフォルトスコア

    def adjust_score_based_on_feedback(self, response_text, project_id):
        """フィードバックの反映状況に基づいてスコアを調整する"""
        adjustment = 0
        if "十分に反映されている" in response_text.lower():
            adjustment += 5  # フィードバックが十分に反映されている場合スコアを5加算
        elif "部分的に反映されている" in response_text.lower():
            adjustment += 3  # 部分的に反映されている場合スコアを3加算
        return adjustment

    async def generate_feedback(self, html_content):
        """HTMLの品質を改善するためのフィードバックを生成する"""
        prompt = f"""以下のHTMLを改善するためのフィードバックを生成してください。
        以下の点に特に注意してフィードバックを提供してください：
        1. HTMLの構造と意味論的な正確さ
        2. アクセシビリティへの配慮
        3. コンテンツの適切な配置と構成
        4. メタデータとSEO対策
        5. インラインスタイルの使用（可能な限り避けるべき）

        HTML:
        {html_content}"""

        response = await self.generate_with_retry(prompt)
        return response.text.strip()  # フィードバックの応答を返す

    async def generate_improvement_prompt(self, proposal, previous_feedback):
        """提案書を改善するためのプロンプトを生成する"""
        prompt = f"""以下の提案書を改善するためのプロンプトを生成してください。
        前回のフィードバック:
        {previous_feedback}

        このフィードバックを踏まえて、提案書の品質を向上させるための具体的な指示を5つ以上挙げてください。
        各指示には、なぜその改善が必要か、どのように実施すべきかを詳細に含めてください。
        以下の点に特に注意して改善指示を提供してください：
        1. 提案書の構成の明確化
        2. 顧客ニーズへの対応の強化
        3. 具体的な実現方法の詳細な説明
        4. ユニークな提案や付加価値の追加
        5. 説得力のある表現や数値の使用

        提案書:
        {proposal}"""

        response = await self.generate_with_retry(prompt)
        return response.text.strip()  # 応答を返す