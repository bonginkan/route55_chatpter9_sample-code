import os
import logging

# ログ設定（INFOレベルでログを出力）
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 提案書やHTMLを保存するディレクトリの定義
PROPOSAL_DIR = "output/proposals"  # 提案書の保存先
HTML_DIR = "output/html"  # HTMLの保存先

# 保存ディレクトリが存在しない場合は作成
os.makedirs(PROPOSAL_DIR, exist_ok=True)  # 提案書用ディレクトリを作成
os.makedirs(HTML_DIR, exist_ok=True)  # HTML用ディレクトリを作成

def save_proposal(project_id, proposal_content):
    """
    提案書を.mdファイルとして保存する関数
    - プロジェクトIDをファイル名に使用し、内容をUTF-8で保存。
    - 提案書の保存に失敗した場合はエラーログを出力し、例外を投げる。
    
    :param project_id: プロジェクトのID
    :param proposal_content: 提案書の内容
    """
    file_name = f"proposal_{project_id}.md"  # ファイル名をプロジェクトIDに基づいて決定
    file_path =os.path.join(PROPOSAL_DIR, file_name)  # 提案書のフルパスを作成
    try:
        # 提案書をファイルに保存
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(proposal_content)
        logger.info(f"プロジェクト {project_id}: 提案書が '{file_path}' に保存されました。")
    except Exception as e:
        # 保存に失敗した場合のエラーログ
        logger.error(f"プロジェクト {project_id}: 提案書の保存中にエラーが発生しました: {e}")
        raise  # エラーが発生した場合は例外を再度投げる

def save_html(project_id, html_content):
    """
    HTMLをファイルとして保存する関数
    - プロジェクトIDをファイル名に使用し、内容をUTF-8で保存。
    - HTMLの保存に失敗した場合はエラーログを出力し、例外を投げる。
    
    :param project_id: プロジェクトのID
    :param html_content: 保存するHTMLの内容
    """
    html_file_name = f"project_{project_id}_index.html"  # HTMLファイル名
    html_file_path = os.path.join(HTML_DIR, html_file_name)  # HTMLの保存パス
    try:
        # HTMLをファイルに保存
        with open(html_file_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        logger.info(f"プロジェクト {project_id}: HTMLが '{html_file_path}' に保存されました。")
    except Exception as e:
        # HTMLの保存に失敗した場合のエラーログ
        logger.error(f"プロジェクト {project_id}: HTMLの保存中にエラーが発生しました: {e}")
        raise  # エラーが発生した場合は例外を再度投げる

def get_file_path(project_id, file_type):
    """
    プロジェクトIDとファイルタイプに基づいてファイルパスを生成する関数
    - 'html', 'proposal'の2種類のファイルタイプに対応。
    - 不明なファイルタイプが指定された場合は例外を投げる。
    
    :param project_id: プロジェクトのID
    :param file_type: 'html', 'proposal'のいずれかのファイルタイプ
    :return: ファイルのパス
    """
    if file_type == 'html':
        # HTMLファイルのパスを返す
        return os.path.join(HTML_DIR, f"project_{project_id}_index.html")
    elif file_type == 'proposal':
        # 提案書のパスを返す
        return os.path.join(PROPOSAL_DIR, f"proposal_{project_id}.md")
    else:
        # 不明なファイルタイプが指定された場合はエラーメッセージとともに例外を投げる
        raise ValueError(f"不明なファイルタイプ: {file_type}")