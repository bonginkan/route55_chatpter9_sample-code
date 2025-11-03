def format_proposal_as_markdown(content):
    """
    提案書の内容をMarkdown形式にフォーマットします。
    
    Parameters:
    - content (str): 提案書の本文となる文字列
    
    Returns:
    - str: Markdown形式でフォーマットされた提案書
    """
    # Markdownのヘッダー "# 提案書" と内容を結合して返す
    return f"# 提案書\n\n{content}"