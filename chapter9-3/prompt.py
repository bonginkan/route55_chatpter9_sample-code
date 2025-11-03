import os
from dotenv import load_dotenv
from langchain.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from tqdm import tqdm
from colorama import Fore, init
import re

# .env ファイルから環境変数を読み込む
load_dotenv()
openai_api_key = os.getenv("OPENAI_API_KEY")

if not openai_api_key:
    raise ValueError("OPENAI_API_KEY が設定されていません。'.env' ファイルにAPIキーを設定するか、直接プログラム内で設定してください。")

# Colorama の初期化
init(autoreset=True)

# OpenAI モデルを初期化
llm = ChatOpenAI(model_name="gpt-4o-mini", openai_api_key=openai_api_key)

# 5つのプロンプトを定義
prompt_1 = PromptTemplate(
    input_variables=["destination"],
    template="{destination}の観光名所を3つ教えてください。"
)

prompt_2 = PromptTemplate(
    input_variables=["landmarks"],
    template="{landmarks}についてさらに詳しく説明してください。"
)

prompt_3 = PromptTemplate(
    input_variables=["details"],
    template="{details}に基づいて、その場所でできるアクティビティを教えてください。"
)

prompt_4 = PromptTemplate(
    input_variables=["activities"],
    template="{activities}をするための予算の目安を教えてください。"
)

prompt_5 = PromptTemplate(
    input_variables=["budget"],
    template="{budget}に基づいて、持ち物リストを教えてください。"
)

# 各プロンプトを LLM にチェーン化
chain_1 = prompt_1 | llm
chain_2 = prompt_2 | llm
chain_3 = prompt_3 | llm
chain_4 = prompt_4 | llm
chain_5 = prompt_5 | llm

# チェーンをつなげる
chains = [chain_1, chain_2, chain_3, chain_4, chain_5]

# 色の定義
colors = [Fore.BLUE, Fore.GREEN, Fore.YELLOW, Fore.CYAN, Fore.MAGENTA]

def clean_text(text):
    """
    回答文を整形し、不要な部分を取り除く関数。
    - 数字やリストの記号を取り除く
    - 空白行を取り除く
    """
    # 不要な番号や記号を除去
    text = re.sub(r'\n[0-9]+\.', '\n', text)  # リスト番号の削除
    text = re.sub(r'\n+', '\n', text)  # 余計な改行を1つにまとめる
    return text.strip()

def main():
    inputs = {
        "destination": "東京",
        "landmarks": "浅草寺、東京スカイツリー、皇居",
        "details": "浅草寺でのお参り、東京スカイツリーの展望台、皇居の庭園散策",
        "activities": "観光、食事、ショッピング",
        "budget": "5万円以内"
    }

    # 各プロセスごとにプロンプトと結果を表示
    for i, chain in tqdm(enumerate(chains), total=len(chains), desc="Processing"):
        color = colors[i % len(colors)]  # 各ステップの色を設定
        prompt_text = list(chain.steps[0].input_variables)[0]  # プロンプトのテキストを取得
        print(f"{color}Step {i + 1} プロンプト:")
        print(f"{color}{prompt_text}: {inputs[prompt_text]}")  # プロンプト内容を色付きで表示

        result = chain.invoke(inputs)
        
        # AIMessageオブジェクトからコンテンツを抽出して整形
        clean_result = clean_text(result.content)  # 結果を整形
        print(f"{color}Step {i + 1} 回答:")
        print(f"{color}{clean_result}")
        print("-" * 80)  # 区切り線

if __name__ == "__main__":
    main()