// ユーザーの入力を送信ボタンまたはEnterキーで処理
document.getElementById('send-btn').addEventListener('click', handleUserInput);
document.getElementById('user-input').addEventListener('keypress', function (e) {
    if (e.key === 'Enter') {
        e.preventDefault(); // Enterキーによるフォームのリロードを防ぐ
        handleUserInput();
    }
});

// ユーザーの入力を処理する関数
function handleUserInput() {
    try {
        const userInput = getUserInput();
        const language = getSelectedLanguage();

        // ユーザー入力と選択した言語が正しいか確認
        if (!userInput || !language) return;

        // チャットログにユーザーの入力を追加
        addChatLog('ユーザー', userInput, 'user-input');

        // プレビューペインに「生成中...」の表示
        startTypingAnimation('コード生成中', 500);

        // API呼び出しでコードを生成
        fetchCodeFromAPI(userInput, language)
            .then(data => {
                // タイピングアニメーションの停止
                stopTypingAnimation();

                // プレビューを更新
                updatePreview(data.code);

                // チャットログにAIの応答を追加
                addChatLog('AI', data.ai_response, 'ai-input');

                // 入力エリアにフォーカスを戻す
                document.getElementById('user-input').focus();
            })
            .catch(error => {
                handleAPIError(error);
            });
    } catch (error) {
        handleUnexpectedError(error);
    }
}

// ユーザーの入力を取得する関数
function getUserInput() {
    const userInput = document.getElementById('user-input').value.trim();
    if (!userInput) {
        alert('コードの要件を入力してください。');
        return null;
    }
    // 入力欄をクリアし、フォーカスを戻す
    document.getElementById('user-input').value = '';
    return userInput;
}

// 選択されたプログラミング言語を取得する関数
function getSelectedLanguage() {
    const language = document.getElementById('language-select').value;
    if (!language) {
        alert('プログラミング言語を選択してください。');
        return null;
    }
    return language;
}

// タイピングアニメーションを開始する関数
let typingInterval;
function startTypingAnimation(typingText = '生成中', intervalTime = 500) {
    const previewContainer = document.getElementById('code-preview');
    let dots = '';

    function updateTyping() {
        dots = dots.length < 3 ? dots + '.' : ''; // ピリオドの追加と削除をループ
        previewContainer.innerHTML = `<div class="typing">${typingText}${dots}</div>`;
    }
    typingInterval = setInterval(updateTyping, intervalTime); // 指定した間隔ごとに更新
}

// タイピングアニメーションを停止する関数
function stopTypingAnimation() {
    clearInterval(typingInterval);
    document.getElementById('code-preview').innerHTML = ''; // コンテンツをクリア
}

// API呼び出しでコードを生成する関数
function fetchCodeFromAPI(userInput, language) {
    return fetch('/generate_code', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ requirement: userInput, language: language })  // "input" を "requirement" に変更
    })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        });
}

// APIエラー発生時の処理
function handleAPIError(error) {
    stopTypingAnimation(); // タイピングアニメーションの停止
    console.error('Error generating code:', error);
    alert(`コード生成中にエラーが発生しました: ${error.message}`);
}

// 予期しないエラーが発生した際の処理
function handleUnexpectedError(error) {
    console.error('Unexpected error:', error);
    alert('予期しないエラーが発生しました。');
}

// プレビューセクションを更新する関数
function updatePreview(code) {
    const codePreview = document.getElementById('code-preview');
    if (!codePreview) {
        console.error('Error: code-preview element is not found.');
        return;
    }

    // コードをエスケープしてからHTMLに挿入
    codePreview.textContent = code;

    // Highlight.jsによるシンタックスハイライトを再適用
    hljs.highlightElement(codePreview);
}

// チャットログにメッセージを追加する関数
function addChatLog(sender, message, cssClass) {
    const chatLog = document.getElementById('chat-log');
    const li = document.createElement('li');
    li.textContent = `${sender}: ${message}`;
    li.classList.add(cssClass);
    chatLog.appendChild(li);

    // 新しいメッセージが見えるようにスクロール
    chatLog.scrollTop = chatLog.scrollHeight;
}