import json
import sqlite3
from datetime import datetime


class HistoryManager:
    def __init__(self, db_path: str = "studio_history.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT,
                    video_format TEXT,
                    language_mode TEXT,
                    title TEXT,
                    selected_hook TEXT,
                    script TEXT,
                    description TEXT,
                    hashtags TEXT,
                    algorithm_score INTEGER,
                    analytics_json TEXT,
                    scenes_json TEXT,
                    video_path TEXT,
                    srt_path TEXT,
                    thumbnail_path TEXT,
                    created_at TEXT
                )
                """
            )

    def save_project(
        self,
        topic: str,
        video_format: str,
        language_mode: str,
        script_data: dict,
        selected_hook: str,
    ) -> int:
        analytics = script_data.get("analytics", {})
        scenes = script_data.get("scenes", [])
        score = int(analytics.get("algorithm_push_score", 90))
        hashtags_str = " ".join(script_data.get("hashtags", []))
        now = datetime.now().strftime("%Y-%m-%d %H:%M")

        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                """
                INSERT INTO projects (
                    topic, video_format, language_mode, title, selected_hook,
                    script, description, hashtags, algorithm_score,
                    analytics_json, scenes_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic,
                    video_format,
                    language_mode,
                    script_data.get("title", topic),
                    selected_hook,
                    script_data.get("script", ""),
                    script_data.get("description", ""),
                    hashtags_str,
                    score,
                    json.dumps(analytics),
                    json.dumps(scenes),
                    now,
                ),
            )
            return cur.lastrowid

    def update_project_content(self, project_id: int, script_data: dict, selected_hook: str = ""):
        analytics = script_data.get("analytics", {})
        scenes = script_data.get("scenes", [])
        hashtags_str = " ".join(script_data.get("hashtags", []))
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                UPDATE projects
                SET title = ?, selected_hook = ?, script = ?, description = ?,
                    hashtags = ?, analytics_json = ?, scenes_json = ?
                WHERE id = ?
                """,
                (
                    script_data.get("title", ""),
                    selected_hook,
                    script_data.get("script", ""),
                    script_data.get("description", ""),
                    hashtags_str,
                    json.dumps(analytics),
                    json.dumps(scenes),
                    project_id,
                ),
            )

    def update_exports(self, project_id: int, video_path: str, srt_path: str, thumbnail_path: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                UPDATE projects
                SET video_path = ?, srt_path = ?, thumbnail_path = ?
                WHERE id = ?
                """,
                (video_path, srt_path, thumbnail_path, project_id),
            )

    def get_all_projects(self) -> list:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
            results = []
            for r in rows:
                item = dict(r)
                try:
                    item["analytics"] = json.loads(item.get("analytics_json") or "{}")
                except Exception:
                    item["analytics"] = {}
                try:
                    item["scenes"] = json.loads(item.get("scenes_json") or "[]")
                except Exception:
                    item["scenes"] = []
                results.append(item)
            return results

    def delete_project(self, project_id: int):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    def clear_all_projects(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM projects")