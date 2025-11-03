from flask import Flask, request, render_template, redirect, url_for
import logging
from typing import Optional
from datetime import datetime
import re
import time  # 追加

def create_app(model_manager, agents_manager, rag_retriever):
    app = Flask(__name__)

    # ロギング設定
    logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)

    logger.info("Flaskアプリケーションの初期化を開始しました")

    @app.route('/', methods=['GET'])
    def index():
        logger.debug("GET / にアクセス")
        return redirect(url_for('ask'))

    @app.route('/ask', methods=['GET', 'POST'])
    def ask():
        if request.method == 'POST':
            user_question = request.form.get('user_question', '').strip()
            if not user_question:
                logger.debug("質問が入力されていません。")
                return render_template('ask.html', question=None, answer="質問が入力されていません。")

            try:
                # 質問の回答を生成
                answer = rag_retriever.answer_question(None, user_question)
                logger.info(f"回答を生成しました: {answer}")
                return render_template('ask.html', question=user_question, answer=answer)

            except Exception as e:
                logger.error(f"質問応答処理中にエラーが発生しました: {e}")
                return render_template('ask.html', question=user_question, answer="エラーが発生しました。")

        return render_template('ask.html', question=None, answer=None)

    @app.route('/recommend', methods=['GET', 'POST'])
    def recommend():
        if request.method == 'POST':
            user_preferences = request.form.get('user_preferences', '').strip()
            min_rent = request.form.get('min_rent', 0, type=int)
            max_rent = request.form.get('max_rent', None, type=int)

            if not user_preferences:
                logger.debug("希望条件が入力されていません。")
                return render_template('recommend.html', recommendations=None, error="希望条件を入力してください。")

            try:
                start_time = time.time()  # 処理時間計測開始
                # 推薦を実行
                recommendations = rag_retriever.recommend_properties(user_preferences, min_rent, max_rent)
                logger.info(f"回答を生成しました: {recommendations}")
                end_time = time.time()  # 処理時間計測終了
                logger.debug(f"推薦処理にかかった時間: {end_time - start_time:.2f} 秒")

                if not recommendations:
                    logger.debug("推薦結果が見つかりませんでした。")
                    return render_template('recommend.html', recommendations=None, error="推薦結果が見つかりませんでした。")

                # 推薦結果を解析して辞書のリストに変換
                parsed_recommendations = []
                current_property = {}
                for line in recommendations.split("\n"):
                    line = line.strip()
                    if not line:
                        continue

                    # 新しい物件の開始を検出（例: 1. **フローラタワー上野**）
                    property_start_match = re.match(r'\d+\.\s+\*\*(.+?)\*\*', line)
                    if property_start_match:
                        if current_property:
                            parsed_recommendations.append(current_property)
                            current_property = {}
                        current_property['property_name'] = property_start_match.group(1)
                        continue

                    # フィールドの抽出（例: - **物件ID**: 110）
                    field_match = re.match(r'-\s+\*\*(.+?)\*\*:\s*(.+)', line)
                    if field_match:
                        field = field_match.group(1)
                        value = field_match.group(2)

                        # フィールド名に応じてキーをマッピング
                        field_map = {
                            "物件ID": "property_id",
                            "エリア": "area",
                            "最寄り駅": "station_full",  # 駅名と徒歩時間を含む
                            "家賃": "rent",
                            "間取り": "layout",
                            "築年数": "build_age",
                            "設備": "equipment",
                            "特徴": "features",
                            "ペット可": "pet_allowed"
                        }

                        key = field_map.get(field)
                        if key:
                            if key == "station_full":
                                # 最寄り駅と駅からの距離を解析
                                station_match = re.match(r'(.+?)駅（駅からの距離:\s*(\d+)分）', value)
                                if station_match:
                                    current_property['station'] = station_match.group(1)
                                    current_property['walk_time'] = int(station_match.group(2))
                                else:
                                    current_property['station'] = value
                                    current_property['walk_time'] = None
                            elif key == "rent":
                                # 家賃のカンマを削除して整数に変換
                                rent_match = re.match(r'([\d,]+)円', value)
                                if rent_match:
                                    current_property[key] = int(rent_match.group(1).replace(',', ''))
                                else:
                                    current_property[key] = value
                            elif key == "build_age":
                                # 築年数から数字を抽出
                                build_age_match = re.match(r'(\d+)年', value)
                                if build_age_match:
                                    current_property[key] = int(build_age_match.group(1))
                                else:
                                    current_property[key] = value
                            else:
                                current_property[key] = value

                # 最後の物件を追加
                if current_property:
                    parsed_recommendations.append(current_property)

                logger.debug(f"解析された推薦物件: {parsed_recommendations}")

                return render_template(
                    'recommend.html',
                    recommendations=parsed_recommendations,
                    error=None,
                    user_preferences=user_preferences,
                    min_rent=min_rent if min_rent > 0 else None,
                    max_rent=max_rent if max_rent else None
                )

            except Exception as e:
                logger.error(f"推薦処理中にエラーが発生しました: {e}")
                return render_template('recommend.html', recommendations=None, error="エラーが発生しました。")

        return render_template('recommend.html', recommendations=None, error=None)

    @app.route('/profile', methods=['GET', 'POST'])
    def profile():
        if request.method == 'POST':
            user_input = request.form.get('user_input', '').strip()
            if not user_input:
                logger.debug("プロファイリング情報が入力されていません。")
                return render_template('profile.html', error="プロファイリング情報を入力してください。")

            try:
                agent = agents_manager.get_agent('RecommendationAgent')
                if not agent:
                    logger.error("RecommendationAgentが見つかりません")
                    raise ValueError("RecommendationAgentが見つかりません。")

                profile_result = agent.perform_task(
                    task='profile',
                    user_input=user_input,
                    model_manager=model_manager
                )

                logger.debug(f"プロファイリング結果: {profile_result}")
                return render_template('profile.html', profile_result=profile_result)

            except Exception as e:
                logger.error(f"プロファイリング処理中にエラーが発生しました: {e}")
                return render_template('profile.html', error="プロファイリング中にエラーが発生しました。もう一度お試しください。")

        return render_template('profile.html')

    @app.errorhandler(404)
    def page_not_found(e):
        logger.warning(f"404エラー: {e}")
        return render_template('404.html'), 404

    @app.errorhandler(Exception)
    def handle_exception(e):
        logger.error(f"予期しないエラーが発生しました: {e}")
        return render_template('ask.html', error="予期しないエラーが発生しました。もう一度お試しください。")

    logger.info("Flaskアプリケーションの初期化が完了しました")
    return app