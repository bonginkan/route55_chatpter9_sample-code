import os
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify
from langchain.memory import ConversationBufferMemory
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain_openai import ChatOpenAI

# 環境変数をロード
load_dotenv()

# Flask アプリのセットアップ
app = Flask(__name__)

# OpenAIのAPIキーとモデル名を取得
openai_api_key = os.getenv("OPENAI_API_KEY")
model_name = os.getenv("AI_MODEL", "gpt-4o-mini")

# ChatOpenAIモデルの初期化
chat_model = ChatOpenAI(openai_api_key=openai_api_key, model=model_name)

# プロンプトテンプレートの設定
template = """You are a chatbot having a conversation with a human.

{chat_history}
Human: {human_input}
Chatbot:"""

prompt = PromptTemplate(
    input_variables=["chat_history", "human_input"], template=template
)

# メモリを使用して会話履歴を管理
memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)

# LLMChainの初期化
llm_chain = LLMChain(
    llm=chat_model,
    prompt=prompt,
    verbose=True,
    memory=memory,
)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    user_input = request.json.get("message")
    if not user_input:
        return jsonify({"error": "No message provided"}), 400

    # 入力を基にAIからの応答を取得
    response = llm_chain.run(human_input=user_input)
    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)