import os
import logging
import xml.etree.ElementTree as ET
from typing import List, Dict, Optional
from langchain.prompts import PromptTemplate
from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.chains import RetrievalQA
from langchain.text_splitter import RecursiveCharacterTextSplitter

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)

class RAGRetriever:
    def __init__(self, config: Dict, conn: Optional[object] = None):
        self.config = config
        self.conn = conn
        logging.info("Embeddingsの初期化を開始します。")

        if not os.getenv("OPENAI_API_KEY"):
            raise ValueError("OPENAI_API_KEYが設定されていません。")

        self.embeddings = OpenAIEmbeddings(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            model="text-embedding-ada-002"
        )
        logging.info("Embeddingsの初期化が完了しました。")

        self.vectorstore = self.create_improved_vectorstore()
        logging.info("ベクターストアの作成またはロードが完了しました。")

        self.qa_chain_cache = None
        logging.info("QAチェーンのキャッシュを初期化しました。")

    def extract_budget_and_preferences_from_question(self, question: str) -> tuple:
        import re
        min_rent = re.search(r'(\d+)[円|万]+以上', question)
        max_rent = re.search(r'(\d+)[円|万]+以下', question)
        preferences = re.search(r'ペット可|駅近|駐車場', question)

        min_rent = int(min_rent.group(1)) if min_rent else None
        max_rent = int(max_rent.group(1)) if max_rent else None
        preferences = preferences.group(0) if preferences else None

        return min_rent, max_rent, preferences

    def fetch_properties_from_db(self) -> List[Dict]:
        if self.conn is None:
            logging.warning("データベース接続が設定されていません。")
            return []
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM properties")
        columns = [column[0] for column in cursor.description]
        properties = [dict(zip(columns, row)) for row in cursor.fetchall()]
        return properties

    def write_properties_to_xml(self, properties: List[Dict], xml_path: str):
        root = ET.Element("properties")
        for prop in properties:
            property_elem = ET.SubElement(root, "property")
            for key, value in prop.items():
                child = ET.SubElement(property_elem, key)
                child.text = str(value)
        tree = ET.ElementTree(root)
        tree.write(xml_path, encoding='utf-8', xml_declaration=True)
        logging.info(f"XMLファイルにデータを書き出しました: {xml_path}")

    def convert_db_to_xml(self, xml_path: str):
        properties = self.fetch_properties_from_db()
        self.write_properties_to_xml(properties, xml_path)

    def load_properties_from_xml(self, xml_path: str) -> List[Dict]:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        properties = []
        for property_elem in root.findall('property'):
            property_data = {
                'property_id': property_elem.find('property_id').text,
                'property_name': property_elem.find('property_name').text,
                'area': property_elem.find('area').text,
                'nearest_station': property_elem.find('nearest_station').text,
                'distance_minutes': int(property_elem.find('distance_minutes').text),
                'monthly_rent': int(property_elem.find('monthly_rent').text),
                'layout': property_elem.find('layout').text,
                'age_of_building': int(property_elem.find('age_of_building').text),
                'equipment': property_elem.find('equipment').text,
                'pets_allowed': property_elem.find('pets_allowed').text,
                'features': property_elem.find('features').text
            }
            properties.append(property_data)
        return properties

    def create_improved_vectorstore(self) -> FAISS:
        logging.info("改善されたベクターストアの作成を開始します。")
        xml_path = 'data/properties.xml'
        self.convert_db_to_xml(xml_path)
        properties = self.load_properties_from_xml(xml_path)
        vectorstore_path = 'data/improved_faiss_index'

        if os.path.exists(vectorstore_path):
            logging.info("改善されたベクターストアのロードを開始します。")
            try:
                vectorstore = FAISS.load_local(vectorstore_path, self.embeddings, allow_dangerous_deserialization=True)
                logging.info("改善されたFAISSベクターストアをキャッシュからロードしました。")
            except Exception as e:
                logging.error(f"ベクターストアのロードに失敗しました: {e}")
                logging.info("新しいベクターストアを作成します。")
                vectorstore = self.create_new_vectorstore(properties)
        else:
            logging.info("新しいベクターストアを作成します。")
            vectorstore = self.create_new_vectorstore(properties)

        return vectorstore

    def create_new_vectorstore(self, properties: List[Dict]) -> FAISS:
        documents = []
        for prop in properties:
            doc = (
                f"<property>"
                f"物件ID: {prop['property_id']}。"
                f"物件名: {prop['property_name']}。"
                f"エリア: {prop['area']}。"
                f"最寄り駅: {prop['nearest_station']}。"
                f"駅からの距離: {prop['distance_minutes']}分。"
                f"家賃: {prop['monthly_rent']}円。"  
                f"間取り: {prop['layout']}。"
                f"築年数: {prop['age_of_building']}年。"
                f"設備: {prop['equipment']}。"
                f"ペット可: {prop['pets_allowed']}。"
                f"特徴: {prop['features']}。"
                f"</property>"
            )
            documents.append(doc)

        logging.info(f"生成されたドキュメント数: {len(documents)}")

        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        split_documents = text_splitter.create_documents(documents)

        vectorstore = FAISS.from_documents(split_documents, self.embeddings)
        vectorstore.save_local('data/improved_faiss_index')
        logging.info("改善されたFAISSベクターストアを新規作成し、キャッシュに保存しました。")
        return vectorstore

    def create_improved_qa_chain(self) -> RetrievalQA:
        logging.info("改善されたQAチェーンの作成を開始します。")
        llm = ChatOpenAI(
            temperature=0,
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            model_name=self.config["model"]["name"]
        )

        prompt_template = """
        あなたは東京都内で10年以上の経験を持つベテラン不動産エージェントです。豊富な知識と経験を活かし、以下の物件リストを基に、ユーザーのニーズに合わせた最適な物件を推薦してください。
        {context}
        質問：
        {question}
        """
        prompt = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "question"]
        )

        qa_chain = RetrievalQA.from_chain_type(
            llm=llm,
            retriever=self.vectorstore.as_retriever(),
            chain_type="stuff",
            chain_type_kwargs={"prompt": prompt}
        )

        logging.info("改善されたQAチェーンの作成が完了しました。")
        self.qa_chain_cache = qa_chain
        return qa_chain

    def answer_question(self, context: Optional[str], question: str) -> str:
        logging.info(f"質問を受信しました: {question}")
        try:
            if self.qa_chain_cache is None:
                self.qa_chain_cache = self.create_improved_qa_chain()
            
            if context is None:
                context = self.vectorstore.similarity_search(question, k=5)
                context = "\n".join([doc.page_content for doc in context])

            answer = self.qa_chain_cache({"query": question, "context": context})
            result = answer.get("result", "回答が見つかりませんでした。")
            logging.info(f"回答を生成しました: {result}")
            return result
        except Exception as e:
            logging.error(f"質問応答中にエラーが発生しました: {e}")
            return "エラーが発生しました。"

    def recommend_properties(self, user_preferences: str, min_rent: Optional[int] = None, max_rent: Optional[int] = None) -> str:
        question = f"以下の条件に合う物件を推薦してください：{user_preferences}"
        properties = self.load_properties_from_xml('data/properties.xml')

        filtered_properties = [prop for prop in properties if
                               (min_rent is None or prop['monthly_rent'] >= min_rent) and
                               (max_rent is None or prop['monthly_rent'] <= max_rent)]

        context = "\n".join([
            f"物件ID: {prop['property_id']}。"
            f"物件名: {prop['property_name']}。"
            f"エリア: {prop['area']}。"
            f"家賃: {prop['monthly_rent']}円。"
            f"駅からの距離: {prop['distance_minutes']}分。"
            f"間取り: {prop['layout']}。"
            f"築年数: {prop['age_of_building']}年。"
            f"設備: {prop['equipment']}。"
            f"ペット可: {prop['pets_allowed']}。"
            f"特徴: {prop['features']}。"
            for prop in filtered_properties
        ])

        recommendations = self.answer_question(context=context, question=question)
        return recommendations