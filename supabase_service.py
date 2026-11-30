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

    def get_google_oauth_url(self, redirect_to: str = "https://tubegen-ai-studio.streamlit.app") -> str:
        res = self.client.auth.sign_in_with_oauth(
            {"provider": "google", "options": {"redirect_to": redirect_to}}
        )
        return getattr(res, "url", "")

    def exchange_oauth_code(self, auth_code: str) -> dict:
        res = self.client.auth.exchange_code_for_session({"auth_code": auth_code})
        if not res.user or not res.session:
            raise ValueError("Google login session failed.")
        meta = res.user.user_metadata or {}
        return {
            "user_id": res.user.id,
            "email": res.user.email,
            "full_name": meta.get("full_name", ""),
            "avatar_url": meta.get("avatar_url", ""),
            "tokens": {
                "access_token": res.session.access_token,
                "refresh_token": res.session.refresh_token,
            },
        }

    def get_creator_profile(self, user_id: str, session_tokens: dict | None = None) -> dict:
        self._restore_session(session_tokens)
        try:
            res = (
                self.client.table("creator_profiles")
                .select("*")
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
            if res.data:
                return res.data[0]
        except Exception:
            pass
        return {
            "user_id": user_id,
            "full_name": "",
            "bio": "",
            "channel_handle": "@DarkAura_HQ",
            "avatar_url": "",
            "plan_tier": "Pro Studio",
        }

    def upsert_creator_profile(
        self,
        user_id: str,
        full_name: str,
        bio: str,
        channel_handle: str,
        avatar_url: str = "",
        plan_tier: str = "Pro Studio",
        session_tokens: dict | None = None,
    ) -> dict:
        self._restore_session(session_tokens)
        payload = {
            "user_id": user_id,
            "full_name": full_name.strip(),
            "bio": bio.strip(),
            "channel_handle": channel_handle.strip(),
            "avatar_url": avatar_url.strip(),
            "plan_tier": plan_tier,
        }
        res = self.client.table("creator_profiles").upsert(payload).execute()
        return res.data[0] if res.data else payload

    def upload_avatar(self, user_id: str, file_bytes: bytes, file_ext: str, session_tokens: dict | None = None) -> str:
        self._restore_session(session_tokens)
        clean_ext = file_ext.lower().lstrip(".")
        if clean_ext not in ("png", "jpg", "jpeg", "webp"):
            clean_ext = "png"
        mime = "image/png" if clean_ext == "png" else ("image/webp" if clean_ext == "webp" else "image/jpeg")
        cloud_path = f"{user_id}/avatar.{clean_ext}"

        self.client.storage.from_("avatars").upload(
            path=cloud_path,
            file=file_bytes,
            file_options={"content-type": mime, "upsert": "true"},
        )
        return self.client.storage.from_("avatars").get_public_url(cloud_path)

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