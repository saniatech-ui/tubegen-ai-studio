import os
from supabase import create_client, Client


class SupabaseService:
    def __init__(self):
        self.url = os.getenv("SUPABASE_URL", "").strip()
        self.key = os.getenv("SUPABASE_KEY", "").strip()
        if not self.url or not self.key:
            raise ValueError("SUPABASE_URL or SUPABASE_KEY is missing in .env")
        self.client: Client = create_client(self.url, self.key)

    def _restore_session(self, session_tokens: dict | None):
        if session_tokens and session_tokens.get("access_token") and session_tokens.get("refresh_token"):
            try:
                self.client.auth.set_session(
                    session_tokens["access_token"],
                    session_tokens["refresh_token"],
                )
            except Exception:
                pass

    def sign_up(self, email: str, password: str) -> dict:
        res = self.client.auth.sign_up({"email": email.strip(), "password": password})
        if not res.user:
            raise ValueError("Signup failed. Check email format or password (min 6 chars).")
        tokens = None
        if res.session:
            tokens = {
                "access_token": res.session.access_token,
                "refresh_token": res.session.refresh_token,
            }
        return {"user_id": res.user.id, "email": res.user.email, "tokens": tokens}

    def sign_in(self, email: str, password: str) -> dict:
        res = self.client.auth.sign_in_with_password({"email": email.strip(), "password": password})
        if not res.user or not res.session:
            raise ValueError("Invalid email or password.")
        return {
            "user_id": res.user.id,
            "email": res.user.email,
            "tokens": {
                "access_token": res.session.access_token,
                "refresh_token": res.session.refresh_token,
            },
        }

    def upload_media_file(self, user_id: str, local_path: str, folder: str = "videos", session_tokens: dict | None = None) -> str:
        if not local_path or not os.path.exists(local_path):
            return ""
        self._restore_session(session_tokens)
        ext = os.path.splitext(local_path)[1].lower()
        mime = "video/mp4" if ext == ".mp4" else "image/png"
        cloud_path = f"{user_id}/{folder}/{os.path.basename(local_path)}"

        with open(local_path, "rb") as f:
            self.client.storage.from_("tubegen-videos").upload(
                path=cloud_path,
                file=f,
                file_options={"content-type": mime, "upsert": "true"},
            )
        return self.client.storage.from_("tubegen-videos").get_public_url(cloud_path)

    def save_cloud_project(
        self,
        user_id: str,
        topic: str,
        video_format: str,
        language_mode: str,
        script_data: dict,
        video_url: str = "",
        thumbnail_url: str = "",
        session_tokens: dict | None = None,
    ) -> str:
        self._restore_session(session_tokens)
        payload = {
            "user_id": user_id,
            "topic": topic,
            "title": script_data.get("title", topic),
            "script": script_data.get("script", ""),
            "video_format": video_format,
            "language_mode": language_mode,
            "video_url": video_url,
            "thumbnail_url": thumbnail_url,
        }
        res = self.client.table("projects").insert(payload).execute()
        if res.data:
            return res.data[0]["id"]
        return ""

    def update_cloud_exports(
        self,
        project_id: str,
        video_url: str,
        thumbnail_url: str,
        session_tokens: dict | None = None,
    ):
        if not project_id:
            return
        self._restore_session(session_tokens)
        self.client.table("projects").update(
            {"video_url": video_url, "thumbnail_url": thumbnail_url}
        ).eq("id", project_id).execute()

    def get_user_projects(self, user_id: str, session_tokens: dict | None = None) -> list:
        self._restore_session(session_tokens)
        res = (
            self.client.table("projects")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data or []

    def delete_cloud_project(self, project_id: str, session_tokens: dict | None = None):
        self._restore_session(session_tokens)
        self.client.table("projects").delete().eq("id", project_id).execute()