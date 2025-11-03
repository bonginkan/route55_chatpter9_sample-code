#python:app.py
# app.py

import logging
import os
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from pydantic import BaseModel, Field, ValidationError, model_validator
import warnings

# DeprecationWarningを無視
warnings.filterwarnings("ignore", category=DeprecationWarning)

# .envファイルの読み込み
load_dotenv()

# Flaskアプリの設定
app = Flask(__name__)

# ログの設定（デバッグモード）
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
app.logger.setLevel(logging.DEBUG)

# LLMの設定（o1-mini-2024-09-12を使用）
from langchain.llms import HuggingFacePipeline
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

# モデル名の設定
model_name = "o1-mini-2024-09-12"  # 正しいモデル名に変更

# トークナイザーとモデルの読み込み
try:
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(model_name)
except Exception as e:
    logging.error(f"モデルの読み込み中にエラーが発生しました: {e}")
    exit(1)

# パイプラインの設定
hf_pipeline = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer,
    max_length=1024,
    temperature=0.7,
    top_p=0.9
)

# LangChainのLLMにパイプラインを設定
llm = HuggingFacePipeline(pipeline=hf_pipeline)

# プロンプトテンプレートの設定
prompt_template = PromptTemplate(
    input_variables=["language", "requirement"],
    template="""
あなたはプロフェッショナルなコードジェネレータです。次の要件に基づいて{language}でディレクトリー構造と具体的なコードを生成してください: {requirement}
"""
)

# LLMChainを使用
code_chain = LLMChain(llm=llm, prompt=prompt_template)

# Pydanticモデルの定義
class CodeRequest(BaseModel):
    language: str = Field(description="The programming language for code generation")
    requirement: str = Field(description="The requirement for the code generation")

    # バリデーションを追加
    @model_validator(mode="before")
    @classmethod
    def validate_language_and_requirement(cls, values: dict) -> dict:
        if not values.get("language"):
            raise ValueError("Language is required.")
        if not values.get("requirement"):
            raise ValueError("Requirement is required.")
        return values

# ルートパスにアクセスした場合の処理
@app.route('/')
def index():
    try:
        return render_template('index.html')
    except Exception as e:
        logging.exception("Error rendering index.html")
        return "Welcome to the Code Generator!", 500

# コード生成のエンドポイント
@app.route('/generate_code', methods=['POST'])
def generate_code():
    try:
        # リクエストの内容をログに記録
        app.logger.debug(f"Received request data: {request.json}")
        
        user_input = request.json

        # Pydanticで入力バリデーション
        try:
            request_data = CodeRequest(**user_input)
        except ValidationError as e:
            app.logger.error(f"Validation error: {e}")
            return jsonify({"error": str(e)}), 400

        # LLMChainを使用してコードを生成
        app.logger.debug(f"Generating code with language: {request_data.language}, requirement: {request_data.requirement}")
        code_content = code_chain.run(language=request_data.language, requirement=request_data.requirement)

        app.logger.debug(f"Generated code: {code_content}")

        return jsonify({
            'code': code_content,
            'ai_response': "コードが生成されました。"
        })
    except Exception as e:
        app.logger.exception("Error generating code")
        return jsonify({"error": f"コード生成中にエラーが発生しました: {str(e)}"}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5555)