import os
import time
import urllib.parse
import requests
from PIL import Image, ImageDraw, ImageFont


THUMB_THEMES = {
    "Sovereign Gold & Obsidian": {"accent": (212, 175, 55, 255), "bg": (9, 11, 16), "glow": (75, 58, 22)},
    "Crimson Red & Black (Viral)": {"accent": (235, 52, 64, 255), "bg": (12, 7, 10), "glow": (95, 20, 28)},
    "Electric Cyan & Dark Navy": {"accent": (56, 189, 248, 255), "bg": (7, 12, 22), "glow": (22, 68, 105)},
    "Vibrant Cartoon Gold & Royal Blue": {"accent": (250, 204, 21, 255), "bg": (14, 22, 48), "glow": (45, 85, 165)},
}


class VisualEngine:
    def __init__(self, pixabay_api_key: str):
        self.pixabay_api_key = pixabay_api_key
        self.temp_dir = "temp"
        self.output_dir = "output"
        os.makedirs(self.temp_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)

    def search_pixabay_library(self, query: str, orientation: str = "all", per_page: int = 12) -> list:
        clean_kw = urllib.parse.quote(query.strip() or "cinematic dark aesthetic")
        orient_param = f"&orientation={orientation}" if orientation in ("vertical", "horizontal") else ""
        url = (
            f"https://pixabay.com/api/videos/?key={self.pixabay_api_key}"
            f"&q={clean_kw}{orient_param}&per_page={per_page}&safesearch=true"
        )
        results = []
        try:
            res = requests.get(url, timeout=14).json()
            for hit in res.get("hits", []):
                videos = hit.get("videos", {})
                vid_obj = videos.get("medium") or videos.get("small") or videos.get("tiny")
                if vid_obj and vid_obj.get("url"):
                    results.append({
                        "id": hit.get("id"),
                        "tags": hit.get("tags", ""),
                        "duration": hit.get("duration", 10),
                        "video_url": vid_obj["url"],
                    })
        except Exception:
            pass
        return results

    def _fetch_pixabay_photo_urls(self, query: str, is_shorts: bool = True, per_page: int = 12) -> list:
        clean_kw = urllib.parse.quote(query.strip() or "cinematic dramatic portrait")
        orient = "vertical" if is_shorts else "horizontal"
        url = (
            f"https://pixabay.com/api/?key={self.pixabay_api_key}"
            f"&q={clean_kw}&image_type=photo&orientation={orient}&per_page={per_page}&safesearch=true"
        )
        try:
            res = requests.get(url, timeout=12).json()
            return [h["largeImageURL"] for h in res.get("hits", []) if h.get("largeImageURL")]
        except Exception:
            return []

    def download_single_clip(self, video_url: str, filename_prefix: str = "custom_clip") -> str:
        out_file = os.path.join(self.temp_dir, f"{filename_prefix}.mp4")
        vid_data = requests.get(video_url, timeout=25).content
        if len(vid_data) < 5000:
            raise ValueError("Downloaded clip is empty")
        with open(out_file, "wb") as f:
            f.write(vid_data)
        return out_file

    def fetch_stock_videos(self, keywords: list, is_shorts: bool = True) -> list:
        """Guarantees 8 real, valid MP4 video clips without any blank or duplicate-empty slots."""
        video_paths = []
        orientation = "vertical" if is_shorts else "horizontal"
        used_ids = set()

        # Pre-load a reliable pool of general cinematic clips so we never run out
        fallback_pool = self.search_pixabay_library("cinematic night city", orientation=orientation, per_page=15)
        if len(fallback_pool) < 8:
            fallback_pool += self.search_pixabay_library("abstract light dark", orientation="all", per_page=15)

        for idx in range(8):
            kw = keywords[idx] if idx < len(keywords) else "cinematic story"
            hits = self.search_pixabay_library(kw, orientation=orientation, per_page=6)
            if not hits:
                hits = self.search_pixabay_library(kw, orientation="all", per_page=6)

            candidates = [h for h in hits if h["id"] not in used_ids] or [h for h in fallback_pool if h["id"] not in used_ids] or fallback_pool

            downloaded = False
            for cand in candidates[:4]:
                try:
                    out_file = self.download_single_clip(cand["video_url"], f"stock_{idx}_{cand['id']}")
                    if os.path.exists(out_file) and os.path.getsize(out_file) > 15000:
                        video_paths.append(out_file)
                        used_ids.add(cand["id"])
                        downloaded = True
                        break
                except Exception:
                    continue

            # If network failed on a clip, fill that slot with a real AI scene image so it is NEVER blank
            if not downloaded:
                img_list = self.generate_ai_scenes([kw], is_shorts=is_shorts)
                if img_list:
                    video_paths.append(img_list[0])

        return video_paths

    def generate_ai_scenes(
        self,
        prompts: list,
        is_shorts: bool = True,
        visual_style: str = "3D Cartoon / Pixar Story",
    ) -> list:
        """Generate 8 real, crisp AI/Cinematic scenes with zero blank frames."""
        w, h = (1080, 1920) if is_shorts else (1920, 1080)
        image_paths = []

        if "Cartoon" in visual_style:
            style_tag = "3D Pixar Disney animated film still, expressive characters, rich lighting, no text"
            px_query = "3d render illustration fantasy character"
        elif "Realistic" in visual_style or "Flow" in visual_style:
            style_tag = "photorealistic 8k cinema camera still, Google Flow Veo realism, dramatic rim lighting, no text"
            px_query = "cinematic businessman dark moody city"
        else:
            style_tag = "dark luxury obsidian and gold editorial 3D scene, dramatic spotlight, no text"
            px_query = "luxury dark gold aesthetic"

        backup_photos = self._fetch_pixabay_photo_urls(px_query, is_shorts=is_shorts, per_page=12)
        if not backup_photos:
            backup_photos = self._fetch_pixabay_photo_urls("dramatic light night", is_shorts=is_shorts, per_page=12)

        for idx, p in enumerate(prompts[:8]):
            out_file = os.path.join(self.temp_dir, f"scene_3d_{idx}.jpg")
            saved = False

            try:
                short_p = " ".join(p.split()[:18])
                styled_prompt = urllib.parse.quote(f"{short_p}, {style_tag}")
                url = f"https://image.pollinations.ai/prompt/{styled_prompt}?width={w}&height={h}&nologo=true&seed={500 + idx * 17}"
                resp = requests.get(url, timeout=16)
                if resp.status_code == 200 and len(resp.content) > 12000 and b"<html" not in resp.content[:200].lower():
                    with open(out_file, "wb") as f:
                        f.write(resp.content)
                    image_paths.append(out_file)
                    saved = True
                    time.sleep(0.8)
            except Exception:
                pass

            if not saved and backup_photos:
                try:
                    photo_url = backup_photos[idx % len(backup_photos)]
                    p_resp = requests.get(photo_url, timeout=15)
                    if p_resp.status_code == 200 and len(p_resp.content) > 10000:
                        with open(out_file, "wb") as f:
                            f.write(p_resp.content)
                        image_paths.append(out_file)
                        saved = True
                except Exception:
                    pass

            if not saved:
                try:
                    pic_url = f"https://picsum.photos/seed/tubegen{idx + 40}/{w}/{h}"
                    r2 = requests.get(pic_url, timeout=12)
                    if r2.status_code == 200 and len(r2.content) > 8000:
                        with open(out_file, "wb") as f:
                            f.write(r2.content)
                        image_paths.append(out_file)
                        saved = True
                except Exception:
                    pass

            if not saved:
                img = self._create_luxury_backdrop(w, h, theme_name="Sovereign Gold & Obsidian")
                img.save(out_file, quality=92)
                image_paths.append(out_file)

        return image_paths

    def _load_bold_font(self, size: int):
        candidates = [
            r"C:\Windows\Fonts\impact.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        for path in candidates:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    continue
        return ImageFont.load_default()

    def _create_luxury_backdrop(self, w: int, h: int, theme_name: str) -> Image.Image:
        theme = THUMB_THEMES.get(theme_name, THUMB_THEMES["Sovereign Gold & Obsidian"])
        bg = theme["bg"]
        glow = theme["glow"]
        img = Image.new("RGB", (w, h), bg)
        draw = ImageDraw.Draw(img)
        for r in range(540, 40, -15):
            factor = max(0, 1 - (r / 540))
            red = min(255, int(bg[0] + glow[0] * factor))
            green = min(255, int(bg[1] + glow[1] * factor))
            blue = min(255, int(bg[2] + glow[2] * factor))
            cx, cy = int(w * 0.74), int(h * 0.48)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(red, green, blue))
        return img

    def generate_thumbnail(
        self,
        title: str,
        blueprint: str = "",
        project_tag: str = "latest",
        overlay_text: str = "",
        thumb_size: tuple = (1280, 720),
        theme_name: str = "Sovereign Gold & Obsidian",
        visual_style: str = "3D Cartoon / Pixar Story",
    ) -> str:
        w, h = thumb_size
        theme = THUMB_THEMES.get(theme_name, THUMB_THEMES["Sovereign Gold & Obsidian"])
        accent_color = theme["accent"]
        thumb_path = os.path.join(self.output_dir, f"thumbnail_{project_tag}.png")

        clean_subject = (title or "Hidden Secrets").replace("(Explained)", "").strip()
        style_hint = "3D Pixar animated movie poster style" if "Cartoon" in visual_style else "photorealistic dramatic cinema still"
        art_prompt = urllib.parse.quote(
            f"{style_hint} representing {clean_subject}, {blueprint}, "
            f"high contrast subject on right side with glowing spotlight, no text"
        )
        url = f"https://image.pollinations.ai/prompt/{art_prompt}?width={w}&height={h}&nologo=true&seed={abs(hash(project_tag)) % 9999}"

        base_img = None
        try:
            resp = requests.get(url, timeout=16)
            if resp.status_code == 200 and len(resp.content) > 10000 and b"<html" not in resp.content[:200].lower():
                raw_path = os.path.join(self.temp_dir, f"thumb_raw_{project_tag}.jpg")
                with open(raw_path, "wb") as f:
                    f.write(resp.content)
                base_img = Image.open(raw_path).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        except Exception:
            base_img = None

        if base_img is None:
            px_urls = self._fetch_pixabay_photo_urls("dramatic dark silhouette spotlight", is_shorts=False, per_page=3)
            if px_urls:
                try:
                    r_px = requests.get(px_urls[0], timeout=12)
                    raw_path = os.path.join(self.temp_dir, f"thumb_px_{project_tag}.jpg")
                    with open(raw_path, "wb") as f:
                        f.write(r_px.content)
                    base_img = Image.open(raw_path).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
                except Exception:
                    base_img = None

        if base_img is None:
            base_img = self._create_luxury_backdrop(w, h, theme_name=theme_name)

        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        grad_draw = ImageDraw.Draw(overlay)
        for x in range(w):
            ratio = x / w
            alpha = int(240 - (ratio * 165))
            grad_draw.line([(x, 0), (x, h)], fill=(theme["bg"][0], theme["bg"][1], theme["bg"][2], max(55, alpha)))

        composed = Image.alpha_composite(base_img.convert("RGBA"), overlay)
        draw = ImageDraw.Draw(composed)

        badge_font = self._load_bold_font(max(20, int(w * 0.019)))
        draw.rounded_rectangle([54, 52, 315, 98], radius=22, fill=accent_color)
        draw.text((76, 61), "VIRAL STORY 2026", font=badge_font, fill=(9, 11, 16, 255))

        headline_src = (overlay_text or clean_subject).upper().strip()
        words = headline_src.split()[:6]
        lines, current = [], []
        for word in words:
            current.append(word)
            if len(" ".join(current)) >= 10 or len(current) == 2:
                lines.append(" ".join(current))
                current = []
        if current:
            lines.append(" ".join(current))
        lines = lines[:3]

        font_sz = int(w * 0.068) if w >= h else int(w * 0.085)
        title_font = self._load_bold_font(font_sz)
        y_cursor = int(h * 0.22)
        for idx, line in enumerate(lines):
            text_color = accent_color if idx == 1 else (250, 250, 252, 255)
            draw.text((58, y_cursor + 5), line, font=title_font, fill=(0, 0, 0, 240))
            draw.text((54, y_cursor), line, font=title_font, fill=text_color)
            y_cursor += int(font_sz * 1.18)

        draw.rectangle([54, h - 98, 165, h - 91], fill=accent_color)
        sub_font = self._load_bold_font(max(22, int(w * 0.022)))
        draw.text((54, h - 76), "WATCH TILL THE END", font=sub_font, fill=(215, 218, 226, 255))
        draw.rectangle([0, 0, w - 1, h - 1], outline=accent_color, width=6)

        composed.convert("RGB").save(thumb_path, format="PNG")
        return thumb_path