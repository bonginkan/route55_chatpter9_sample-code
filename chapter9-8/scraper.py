import os
import time
from urllib.parse import urlparse, urljoin, urldefrag
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

# 既に保存したURLを追跡するセット（重複を避けるため）
visited_urls = set()
# 既にダウンロードしたファイルを追跡するセット
downloaded_files = set()

def create_output_directory(base_url):
    """出力用のディレクトリを作成します"""
    # URLを解析してディレクトリ名を決定
    parsed_url = urlparse(base_url)
    dir_name = f"{parsed_url.netloc}_{parsed_url.path.strip('/').replace('/', '_')}"
    # 出力先ディレクトリを作成（存在しない場合は作成）
    output_dir = os.path.join('Outputs', dir_name)
    os.makedirs(output_dir, exist_ok=True)
    return output_dir

def get_source_code(url):
    """指定されたURLのページソースを取得します"""
    try:
        # Chromeのヘッドレスモード（ブラウザをUIなしで動かす）オプションを設定
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--no-sandbox')

        # ChromeDriverを起動
        driver = webdriver.Chrome(options=chrome_options)

        # 指定されたURLにアクセス
        driver.get(url)
        time.sleep(3)  # ページが完全に読み込まれるのを待つ

        # ページのソースコードを取得
        page_source = driver.page_source

        # ブラウザを終了
        driver.quit()
        return page_source
    except Exception as e:
        # エラーが発生した場合のログを表示
        print(f"エラーが発生しました: {e}")
        return None

def extract_links(base_url, page_source):
    """ページ内のリンクをすべて抽出します"""
    # BeautifulSoupでHTMLを解析
    soup = BeautifulSoup(page_source, 'html.parser')
    links = set()
    # ページ内のすべてのアンカータグを取得し、リンクを集める
    for anchor in soup.find_all('a', href=True):
        # ベースURLを基にリンクを絶対パスに変換
        link = urljoin(base_url, anchor['href'])
        parsed_link = urlparse(link)

        # 同じドメインのリンクかつページ内リンク(#)を無視
        if parsed_link.netloc == urlparse(base_url).netloc:
            # ページ内リンクを除去（#部分を削除）
            defrag_link, _ = urldefrag(link)
            links.add(defrag_link)

    return links

def download_resource(base_url, resource_url, output_dir):
    """CSSやJavaScriptなどのリソースをダウンロードします"""
    # リソースがすでにダウンロード済みであれば処理をスキップ
    if resource_url in downloaded_files:
        return

    try:
        # リソースのURLにリクエストを送信
        response = requests.get(resource_url, timeout=10)
        if response.status_code == 200:
            # リソースのパスを解析
            parsed_url = urlparse(resource_url)
            resource_path = parsed_url.path.lstrip('/')
            # 出力先のファイルパスを作成
            resource_output_path = os.path.join(output_dir, resource_path)
            os.makedirs(os.path.dirname(resource_output_path), exist_ok=True)

            # リソースをファイルに書き込む
            with open(resource_output_path, 'wb') as f:
                f.write(response.content)
            downloaded_files.add(resource_url)
            print(f"{resource_url} をダウンロードしました。")
        else:
            # ダウンロードに失敗した場合
            print(f"{resource_url} のダウンロードに失敗しました。ステータスコード: {response.status_code}")
    except Exception as e:
        # ダウンロード中にエラーが発生した場合
        print(f"{resource_url} のダウンロード中にエラーが発生しました: {e}")

def update_resource_paths(soup, base_url, output_dir):
    """HTML内のCSSやJavaScriptのパスをローカルのものに変更します"""
    # link, script, imgタグを順に処理してリソースのパスを更新
    for tag in soup.find_all(['link', 'script', 'img']):
        if tag.name == 'link' and tag.get('href'):
            # リソースのURLを取得し、ローカルにダウンロード
            original_url = urljoin(base_url, tag['href'])
            parsed_url = urlparse(original_url)
            if parsed_url.netloc == urlparse(base_url).netloc:
                download_resource(base_url, original_url, output_dir)
                # パスをローカルファイル用に更新
                tag['href'] = os.path.relpath(os.path.join(output_dir, parsed_url.path.lstrip('/')), output_dir)
        elif tag.name == 'script' and tag.get('src'):
            original_url = urljoin(base_url, tag['src'])
            parsed_url = urlparse(original_url)
            if parsed_url.netloc == urlparse(base_url).netloc:
                download_resource(base_url, original_url, output_dir)
                tag['src'] = os.path.relpath(os.path.join(output_dir, parsed_url.path.lstrip('/')), output_dir)
        elif tag.name == 'img' and tag.get('src'):
            original_url = urljoin(base_url, tag['src'])
            parsed_url = urlparse(original_url)
            if parsed_url.netloc == urlparse(base_url).netloc:
                download_resource(base_url, original_url, output_dir)
                tag['src'] = os.path.relpath(os.path.join(output_dir, parsed_url.path.lstrip('/')), output_dir)
    return soup

def fetch_and_save_content(url, output_dir):
    """指定されたURLのソースコードを取得し、保存します"""
    # ページ内リンクを無視したURLを基に保存済みを確認
    defrag_url, _ = urldefrag(url)

    if defrag_url in visited_urls:
        # 既に保存済みのURLはスキップ
        return

    try:
        visited_urls.add(defrag_url)  # URLを訪問済みとして記録
        page_source = get_source_code(defrag_url)
        if page_source:
            # BeautifulSoupオブジェクトを作成してHTMLを解析
            soup = BeautifulSoup(page_source, 'html.parser')

            # リソースのダウンロードとパスの更新
            soup = update_resource_paths(soup, defrag_url, output_dir)

            # ファイル名を決定
            file_name = urlparse(defrag_url).path.strip('/').replace('/', '_') or 'index'
            if not file_name.endswith('.html'):
                file_name += '.html'

            # ソースコードをファイルに保存
            file_path = os.path.join(output_dir, file_name)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(str(soup))
            print(f"{defrag_url} のソースコードを保存しました。")

            # ページ内リンクを抽出して新たに処理
            links = extract_links(defrag_url, str(soup))
            return links
        else:
            print(f"{defrag_url} のソースコードを取得できませんでした。")
    except Exception as e:
        # エラーが発生した場合
        print(f"{defrag_url} の取得に失敗しました: {e}")

def main(base_url):
    # 出力ディレクトリを作成
    output_dir = create_output_directory(base_url)

    # 最初のURLを処理してリンクを取得
    links_to_process = fetch_and_save_content(base_url, output_dir)

    # 並列処理でリンクを辿る
    if links_to_process:
        # ThreadPoolExecutorを使って最大5スレッドで並列処理
        with ThreadPoolExecutor(max_workers=5) as executor:
            # 各リンクを非同期に処理
            future_to_url = {executor.submit(fetch_and_save_content, link, output_dir): link for link in links_to_process}

            # すべてのタスクの完了を待つ
            for future in as_completed(future_to_url):
                link = future_to_url[future]
                try:
                    new_links = future.result()
                    if new_links:
                        # 新たなリンクも並列処理で辿る
                        for new_link in new_links:
                            if new_link not in visited_urls:
                                future_to_url[executor.submit(fetch_and_save_content, new_link, output_dir)] = new_link
                except Exception as e:
                    print(f"{link} の処理中にエラーが発生しました: {e}")

if __name__ == "__main__":
    # 基本となるURLを入力
    base_url = input("URLを入力してください: ")
    # メイン処理を開始
    main(base_url)