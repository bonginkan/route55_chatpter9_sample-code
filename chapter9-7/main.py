import os
import sys
import asyncio
import re
from dotenv import load_dotenv
from agents.ocr_agent import perform_ocr_with_gpt4o
from agents.db_agent import save_business_card_to_db
from agents.email_agent import create_email_draft, init_email_agent
from config import OPENAI_API_KEY, LANGSMITH_API_KEY

# Load .env file
load_dotenv()

# Add root directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/../')

def load_email_template(template_path):
    try:
        with open(template_path, 'r', encoding='utf-8') as file:
            return file.read()
    except FileNotFoundError:
        print(f"テンプレートファイルが見つかりません: {template_path}")
        return None
    except Exception as e:
        print(f"テンプレートの読み込みエラー: {e}")
        return None

def parse_ocr_output(ocr_output):
    if not ocr_output:
        print("OCR output is empty")
        return None

    patterns = {
        'name': r"\*\*氏名\*\*: ([^\n]+)",
        'company': r"\*\*会社名\*\*: ([^\n]+)",
        'position': r"\*\*役職\*\*: ([^\n]+)",
        'phone': r"\*\*電話番号\*\*: ([^\n]+)",
        'email': r"\*\*メールアドレス\*\*: ([^\n]+)"
    }
    
    card_info = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, ocr_output)
        card_info[key] = match.group(1) if match else None
        print(f"Extracted {key}: {card_info[key]}")

    if all(card_info.values()):
        print("All fields successfully extracted")
        return card_info
    else:
        print("Some fields are missing in the OCR output.")
        print("Extracted information:")
        for key, value in card_info.items():
            if value is None:
                print(f"  {key}: Missing")
            else:
                print(f"  {key}: {value}")
        return None

async def step1_perform_ocr(image_path):
    print(f"Step 1: Performing OCR on {image_path}")
    try:
        ocr_output = await perform_ocr_with_gpt4o(image_path)
        return parse_ocr_output(ocr_output)
    except Exception as e:
        print(f"OCR処理中にエラーが発生しました: {e}")
        return None

async def step2_save_to_db(card_info):
    print("Step 2: Saving to database")
    try:
        await save_business_card_to_db(card_info)
    except Exception as e:
        print(f"データベース保存中にエラーが発生しました: {e}")

async def step3_generate_email(card_info, template, sales_info):
    print("Step 3: Generating email")
    email_draft = create_email_draft(template, card_info, sales_info)
    
    if not email_draft:
        print("メールの下書き生成に失敗しました")
        return None

    try:
        client = await init_email_agent()
        if client:
            result = await client.create_run(
                name="EmailDraftGeneration",
                run_type="llm",
                inputs={"email_content": email_draft}
            )
            print("LangSmith agent result:")
            print(result)
        else:
            print("LangSmithクライアントの初期化に失敗しました。メールの下書きのみを返します。")
    except Exception as e:
        print(f"LangSmithエラー: {e}")

    return email_draft

async def process_single_image(image_path, template, sales_info):
    try:
        # Step 1: OCR
        card_info = await step1_perform_ocr(image_path)
        if not card_info:
            print(f"有効な名刺情報を抽出できませんでした: {image_path}")
            return

        # Step 2: Save to DB
        await step2_save_to_db(card_info)

        # Step 3: Generate Email
        email_draft = await step3_generate_email(card_info, template, sales_info)
        
        if email_draft:
            print(f"生成されたメール ({image_path}):")
            print(email_draft)
        else:
            print(f"メール生成に失敗しました: {image_path}")

    except Exception as e:
        print(f"画像処理中にエラーが発生しました {image_path}: {e}")

async def process_all_images(directory):
    # Load email template
    template_path = os.path.join(os.path.dirname(__file__), "templates", "mail_template.txt")
    template = load_email_template(template_path)
    if not template:
        print("メールテンプレートの読み込みに失敗しました")
        return

    # Sales information
    sales_info = {
        "sales_name": "山田太郎",
        "sales_title": "営業課長",
        "sales_company": "日本商事",
        "meeting_date": "2024年10月1日"
    }

    image_files = [f for f in os.listdir(directory) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    if not image_files:
        print(f"処理対象の画像ファイルが {directory} に見つかりません")
        return

    for filename in image_files:
        image_path = os.path.join(directory, filename)
        await process_single_image(image_path, template, sales_info)

if __name__ == "__main__":
    data_directory = os.path.join(os.path.dirname(__file__), "data")
    asyncio.run(process_all_images(data_directory))