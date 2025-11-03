import os
import json

class CacheManager:
    def __init__(self, cache_dir='cache'):
        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)

    def _get_project_cache_path(self, project_id):
        return os.path.join(self.cache_dir, f"project_{project_id}.json")

    def get_proposal(self, project_id):
        cache_path = self._get_project_cache_path(project_id)
        if os.path.exists(cache_path):
            with open(cache_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
                return data.get('proposal')
        return None

    def cache_proposal(self, project_id, proposal):
        cache_path = self._get_project_cache_path(project_id)
        data = {}
        if os.path.exists(cache_path):
            with open(cache_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
        data['proposal'] = proposal
        with open(cache_path, 'w', encoding='utf-8') as file:
            json.dump(data, file, ensure_ascii=False, indent=4)

    def get_html(self, project_id):
        cache_path = self._get_project_cache_path(project_id)
        if os.path.exists(cache_path):
            with open(cache_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
                return data.get('html')
        return None

    def cache_html(self, project_id, html):
        cache_path = self._get_project_cache_path(project_id)
        data = {}
        if os.path.exists(cache_path):
            with open(cache_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
        data['html'] = html
        with open(cache_path, 'w', encoding='utf-8') as file:
            json.dump(data, file, ensure_ascii=False, indent=4)

    def clear_cache(self, project_id):
        cache_path = self._get_project_cache_path(project_id)
        if os.path.exists(cache_path):
            os.remove(cache_path)
            print(f"プロジェクト {project_id} のキャッシュをクリアしました。")
        else:
            print(f"プロジェクト {project_id} のキャッシュが見つかりません。")