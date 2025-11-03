マルチエージェントウェブ開発システム

#概要

このシステムは、顧客の要件に基づいてウェブサイトの提案書とコンテンツを自動生成するために設計されています。提案書の作成、HTMLの生成、品質保証など、コンテンツ制作プロセスのさまざまな側面を処理するために、マルチエージェントアプローチを採用しています。

#主な特徴

	•	マルチエージェントシステム: 独立したエージェントを使用して複数のプロジェクトを同時に管理。
	•	自動提案書生成: Gemini Modelを使用してプロジェクト提案書を作成し、改善。
	•	HTML生成: 承認された提案書に基づいてウェブサイトコードを自動生成。
	•	品質保証: 自動評価と改善サイクルを実装。
	•	キャッシュメカニズム: 生成されたコンテンツを効率的に保存および取得。
	•	レート制限: APIリクエストを管理し、クォータの枯渇を防止。
	•	ヒューマンインザループ: プロセスの重要な段階でユーザーの承認を組み込む。

#システムフロー

	1.	顧客の要望を取得
└──→ 顧客の要望リストを取得
	2.	RAGを参照
	3.	MultiAgentManagerにプロジェクトを追加
└──→ 各プロジェクトエージェントを生成
	4.	ProjectAgent実行 (最大3回の繰り返し)
├──→ 提案書を生成 (Gemini Model)
├──→ 提案書を保存 (output/proposals/)
├──→ 提案書を提示 (catコマンドで顧客に提示)
	5.	提案書の提示と承認
├──→ 承認されたら次に進む
├──→ 承認されなければ、提案書を改善
	6.	品質評価 (提案書)
├──→ 品質評価スコアが80以上であればHTML生成へ
└──→ それ以下の場合、提案書を再生成
	7.	フィードバックループ (最大3回の繰り返し)
├──→ HTMLの品質スコアを評価
├──→ 品質評価スコアが80以上であればプロセス終了
└──→ それ以下の場合、フィードバックを生成しHTMLを改善
	8.	制作物の提示と納品
├──→ HTMLをブラウザで自動表示し顧客に提示
└──→ 承認されたらプロジェクト終了

#ディレクトリ構造

#Artifact
graph TD
    A[開始] --> B[1. 顧客の要望を取得]
    B --> C[2. RAGを参照]
    C --> D[3. MultiAgentManagerにプロジェクトを追加]
    D --> E[4. ProjectAgent実行]
    E --> F[提案書を生成 Gemini Model]
    F --> G[提案書を保存 output/proposals/]
    G --> H[提案書を内部でブラッシュアップ]
    H --> I{5. 提案書を提示<br>承認?}
    I -->|Yes| J[6. HTML生成]
    I -->|No| E
    J --> K[HTMLを生成 Gemini Model]
    K --> L[HTMLを保存 output/html_css/]
    L --> M[7. 自己評価]
    M --> N{品質スコア >= 80?}
    N -->|Yes| O[8. 制作物を提示]
    N -->|No| P[フィードバック生成]
    P --> J
    O --> Q{顧客承認?}
    Q -->|Yes| R[プロジェクト終了]
    Q -->|No| J
    R --> S[終了]       

.
├── agents
│   ├── __init__.py
│   ├── cache_manager.py
│   ├── content_generator.py
│   ├── file_manager.py
│   ├── proposal_formatter.py
│   └── quality_checker.py
├── cache
│   └── project_Sample Project.json
├── design_prompt.txt
├── docs
├── gemini_cache.json
├── main.py
├── multi_agents_framework.py
├── output
│   ├── html
│   │   └── project_Sample Project_index.html
│   └── proposals
│       └── proposal_Sample Project.md
├── prompt_template.xml
├── proposal_template.txt
├── rag
│   └── sample.html
├── readme.md
└── requirements.txt

#主要コンポーネント

	•	MultiAgentManager (multi_agents_framework.py): 複数のプロジェクトエージェントを統括します。
	•	ProjectAgent (multi_agents_framework.py): 個別のプロジェクトライフサイクルを管理します。
	•	GeminiModel (agents/content_generator.py): コンテンツ生成のためにGemini APIとインターフェースします。
	•	CacheManager (agents/cache_manager.py): 生成されたコンテンツのキャッシングを処理します。
	•	QualityChecker (agents/quality_checker.py): 生成されたコンテンツを評価し、フィードバックを提供します。
	•	FileManager (agents/file_manager.py): 生成されたファイルの保存と管理を行います。

#使用方法

必要なライブラリをインストールします：
pip install -r requirements.txt

Gemini API キーを含む環境変数を設定します：
export GEMINI_API_KEY=your_api_key_here

メインスクリプトを実行してプロジェクト生成プロセスを開始します：
python main.py

プロンプトに従って顧客の要件を入力します。

例）
ボンギンカン美容院のHPを作りたい,髪型のカット事例を追加したい,問い合わせフォームは欲しい,洗練した雰囲気にしてほしい,ランディンページ1枚でいい

生成された提案書をレビューし、承認または修正依頼を行います。
yes/no
最終的なHTMLをブラウザで確認し、承認します。
yes/no

参考：プログラムの中断は[Ctrl+C]

#注意事項

	•	このシステムは自動化と人間による監督のバランスを取っています。重要な段階でのユーザー承認を通じて品質管理を維持しながら、効率的な制作を確保します。
	•	API使用量に注意してください。レート制限（RATE_LIMIT = 60回/分）が設定されていますが、長時間の使用では追加のコストが発生する可能性があります。
	•	生成されたコンテンツはoutput/ディレクトリに保存されます。定期的にこのディレクトリをバックアップすることをお勧めします。

#トラブルシューティング

	•	APIエラーが発生した場合は、APIキーが正しく設定されているか確認してください。
	•	生成されたコンテンツの品質が期待を下回る場合は、SATISFACTION_THRESHOLDの値を調整することを検討してください。

#今後の改善点

	•	ユーザーインターフェースの改善
	•	より高度な機械学習モデルの統合
	•	多言語サポートの追加

このバージョンは、構造が明確で、使用方法や注意点がわかりやすく記載されています。また、読者がシステムの機能や使い方を理解しやすくするための情報も充実しています。