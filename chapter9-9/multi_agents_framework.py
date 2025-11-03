import os
import asyncio
import logging
import time
from agents.content_generator import GeminiModel
from agents.quality_checker import QualityChecker
from agents.cache_manager import CacheManager
from agents.file_manager import save_proposal, save_html, get_file_path
from agents.proposal_formatter import format_proposal_as_markdown
from tqdm.asyncio import tqdm # type: ignore
import webbrowser
from colorama import init, Fore, Style # type: ignore

# Initialize colorama
init(autoreset=True)

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load templates from external files
def load_template(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()
    except FileNotFoundError:
        logger.error(f"Template file not found: {file_path}")
        raise

PROMPT_TEMPLATE = load_template('prompt_template.xml')
PROPOSAL_TEMPLATE = load_template('proposal_template.txt')
DESIGN_PROMPT_TEMPLATE = load_template('design_prompt.txt')

class MultiAgentManager:
    def __init__(self, max_iterations=3, satisfaction_threshold=80, rate_limiter=None):
        self.projects = {}
        self.max_iterations = max_iterations
        self.satisfaction_threshold = satisfaction_threshold
        self.rate_limiter = rate_limiter

    def add_project(self, project_id, customer_requirements, company_name, rag_examples=None):
        """Add a project to the task queue"""
        model = GeminiModel(rate_limiter=self.rate_limiter)
        quality_checker = QualityChecker(rate_limiter=self.rate_limiter)
        cache_manager = CacheManager()
        project_agent = ProjectAgent(
            project_id, model, quality_checker, cache_manager,
            self.max_iterations, self.satisfaction_threshold,
            customer_requirements, company_name, rag_examples
        )
        self.projects[project_id] = project_agent
        logger.info(f"Project {project_id} added to the task queue.")

    def reset_project(self, project_id):
        """Reset a project"""
        if project_id in self.projects:
            self.projects[project_id].reset()
            logger.info(f"Project {project_id} has been reset.")
        else:
            logger.warning(f"Project {project_id} not found.")

    async def run_all(self):
        """Run all projects concurrently"""
        if not self.projects:
            logger.warning("No projects to run.")
            return {}

        logger.info(f"Running {len(self.projects)} projects concurrently.")
        results = await asyncio.gather(*(project.run() for project in self.projects.values()))
        logger.info("All projects have completed execution.")
        return {project_id: result for project_id, result in zip(self.projects.keys(), results)}

    async def improve_html(self, project_id):
        """Improve HTML for a specific project"""
        if project_id in self.projects:
            return await self.projects[project_id].improve_html()
        else:
            logger.warning(f"Project {project_id} not found.")
            return None

    async def review_and_improve_files(self, directory='output'):
        """指定されたディレクトリ内のファイルをレビューし、改善する。"""
        files = self.list_files(directory)
        for file_path in files:
            content = self.read_file(file_path)
            improved_content = await self.send_to_gemini_for_review(content)
            self.save_file(file_path, improved_content)
            logger.info(f"ファイル {file_path} がレビューされ、改善されました。")

        logger.info("すべてのファイルがレビューされ、改善されました。")

    def list_files(self, directory):
        """指定されたディレクトリ内のすべてのファイルをリストアップする。"""
        return [os.path.join(directory, f) for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]

    def read_file(self, file_path):
        """ファイルの内容を読み込む。"""
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()

    async def send_to_gemini_for_review(self, content):
        """ファイルの内容をGeminiに送信してレビューと改善を行う。"""
        return await self.model.review_content(content)

    def save_file(self, file_path, content):
        """改善された内容をファイルに保存する。"""
        with open(file_path, 'w', encoding='utf-8') as file:
            file.write(content)

class ProjectAgent:
    def __init__(self, project_id, model, quality_checker, cache_manager, max_iterations, satisfaction_threshold, customer_requirements, company_name, rag_examples=None):
        self.project_id = project_id
        self.model = model
        self.quality_checker = quality_checker
        self.cache_manager = cache_manager
        self.max_iterations = max_iterations
        self.satisfaction_threshold = satisfaction_threshold
        self.customer_requirements = customer_requirements
        self.company_name = company_name
        self.rag_examples = rag_examples
        self.best_proposal = ""

    async def run(self):
        """Run the project tasks"""
        logger.info(f"Running project {self.project_id}")
        self.best_proposal = await self.generate_and_evaluate_proposal()
        best_html = await self.generate_and_improve_html()
        return {"proposal": self.best_proposal, "html": best_html}

    async def generate_and_evaluate_proposal(self):
        """Generate and evaluate proposal"""
        best_proposal = ""
        best_score = 0

        progress_bar = tqdm(range(self.max_iterations), desc="提案書の改善", leave=False)

        for iteration in progress_bar:
            proposal = await self.model.generate_proposal(self.customer_requirements, self.company_name)
            score, feedback = await self.quality_checker.evaluate_proposal(proposal, self.project_id)

            if score > best_score:
                best_proposal = proposal
                best_score = score

            if score >= self.satisfaction_threshold:
                logger.info(f"Project {self.project_id}: 提案書が品質チェックを通過しました。スコア: {score}")
                break

            if iteration < self.max_iterations - 1:
                logger.info(f"Project {self.project_id}: 提案書の品質が不十分です。スコア: {score}。改善中...")
                improvement_prompt = f"以下のフィードバックに基づいて提案書を改善してください:\n{feedback}\n\n提案書:\n{proposal}"
                proposal = await self.model.generate(proposal=False, prompt=improvement_prompt)
            else:
                logger.warning(f"Project {self.project_id}: 最大試行回数に達しました。最良の提案書を使用します。スコア: {best_score}")

        progress_bar.close()
        save_proposal(self.project_id, best_proposal)
        return best_proposal

    async def generate_and_improve_html(self):
        """Generate and improve HTML"""
        best_html = ""
        best_score = 0

        progress_bar = tqdm(range(self.max_iterations), desc="HTMLの改善", leave=False)

        for iteration in progress_bar:
            design_prompt = DESIGN_PROMPT_TEMPLATE.format(proposal=self.best_proposal)
            if self.rag_examples:
                design_prompt += f"\n\n参考にするHTMLの例:\n{self.rag_examples}"
            
            html_content = await self.model.generate(proposal=False, prompt=design_prompt)
            
            if isinstance(html_content, list):
                html_content = html_content[0] if html_content else ""

            if not isinstance(html_content, str):
                html_content = str(html_content)

            if "<html" not in html_content.lower():
                html_content = f"<html><body>{html_content}</body></html>"

            save_html(self.project_id, html_content)
            self.cache_manager.cache_html(self.project_id, html_content)

            self.display_file_content(get_file_path(self.project_id, 'html'))

            score, feedback = await self.quality_checker.evaluate_html(html_content, self.project_id)
            logger.info(f"Project {self.project_id}: HTML評価スコア: {score}")

            if score > best_score:
                best_html = html_content
                best_score = score

            if score >= self.satisfaction_threshold:
                logger.info(f"Project {self.project_id}: HTMLが品質チェックを通過しました。スコア: {score}")
                break

            if iteration < self.max_iterations - 1:
                logger.info(f"Project {self.project_id}: HTMLの品質が不十分です。スコア: {score}。改善中...")
                improvement_prompt = f"以下のフィードバックに基づいてHTMLを改善してください:\n{feedback}\n\nHTML:\n{html_content}"
                if self.rag_examples:
                    improvement_prompt += f"\n\n参考にするHTMLの例:\n{self.rag_examples}"
                html_content = await self.model.generate(proposal=False, prompt=improvement_prompt)
            else:
                logger.warning(f"Project {self.project_id}: 最大試行回数に達しました。最良のHTMLを使用します。スコア: {best_score}")

        progress_bar.close()

        save_html(self.project_id, best_html)
        self.open_in_browser(get_file_path(self.project_id, 'html'))

        return best_html

    def display_proposal_content(self, proposal_content):
        """Display proposal content"""
        print(Fore.YELLOW + "提案書の内容:" + Style.RESET_ALL)
        for line in proposal_content.splitlines():
            print(Fore.YELLOW + line + Style.RESET_ALL)
            time.sleep(0.05)

    def display_file_content(self, filepath):
        """ファイルの内容を表示"""
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as file:
                content = file.read()
                if filepath.endswith('.html'):
                    print(Fore.GREEN + "HTML Content:" + Style.RESET_ALL)
                    print(content)
                else:
                    print(content)
        else:
            logger.warning(f"File not found: {filepath}")

    def open_in_browser(self, filepath):
        """ファイルをデフォルトのブラウザで開く"""
        if os.path.exists(filepath):
            webbrowser.open(filepath)
        else:
            logger.warning(f"Cannot open file in browser. File not found: {filepath}")

    def reset(self):
        """Reset project state"""
        self.cache_manager.clear_cache(self.project_id)
        logger.info(f"Project {self.project_id} has been reset.")

def main():
    # この関数は必要に応じて実装してください
    pass

if __name__ == "__main__":
    main()