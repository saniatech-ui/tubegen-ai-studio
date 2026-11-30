import asyncio
import json
import os
import re
import subprocess
import time
import urllib.parse
import requests
from google import genai
from google.genai import types


AI_VOICE_OPTIONS = {
    "English - Deep Male Storyteller (Dark Psychology / History)": "en-US-ChristopherNeural",
    "English - Expressive Female Narrator (Stories / AI)": "en-US-AriaNeural",
    "English - British Cinematic Male (Documentary)": "en-GB-RyanNeural",
    "English - Young Energetic Male (Viral Shorts)": "en-US-GuyNeural",
    "Urdu / Hindi - Natural Urdu Voice (Pakistan / India)": "ur",
    "Hindi / Urdu - Natural Hindi Story Voice": "hi",
}


class AIService:
    def __init__(self, api_key: str):
        self.api_key = (api_key or "").strip()
        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        self.client = genai.Client(api_key=self.api_key) if self.api_key else None
        self.active_engine_used = "OpenRouter AI" if self.openrouter_api_key else "Google Gemini 3.0 Flash"

    def _extract_json(self, raw_text: str):
        cleaned = re.sub(r"```(?:json)?", "", raw_text or "").replace("```", "").strip()
        try:
            return json.loads(cleaned)
        except Exception:
            match = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            raise ValueError("AI returned non-JSON text. Please retry.")

    def _call_openrouter(self, prompt: str) -> str:
        if not self.openrouter_api_key:
            raise ValueError("OPENROUTER_API_KEY is missing in .env")
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "TubeGen AI Studio",
        }
        free_models = [
            "meta-llama/llama-3.3-70b-instruct:free",
            "google/gemma-3-27b-it:free",
            "openrouter/free",
        ]
        last_err = None
        for mod in free_models:
            try:
                payload = {
                    "model": mod,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a strict JSON generator. Return ONLY valid JSON with zero markdown or commentary.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.75,
                }
                resp = requests.post(url, headers=headers, json=payload, timeout=30)
                resp.raise_for_status()
                data = resp.json()
                self.active_engine_used = f"OpenRouter ({mod.split('/')[-1]})"
                return data["choices"][0]["message"]["content"].strip()
            except Exception as e:
                last_err = e
                continue
        raise last_err

    def _call_gemini(self, prompt: str, as_json: bool = False) -> str:
        if not self.client:
            raise ValueError("GEMINI_API_KEY is missing in .env")

        candidates = ["gemini-3.0-flash", "gemini-3-flash-preview"]
        config = (
            types.GenerateContentConfig(response_mime_type="application/json")
            if as_json
            else None
        )

        last_err = None
        for model_name in candidates:
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
                self.active_engine_used = f"Google {model_name}"
                return response.text.strip()
            except Exception as e:
                last_err = e
                time.sleep(0.6)
        raise last_err

    def _call_live_llm_json(self, prompt: str):
        errors = []
        if self.openrouter_api_key:
            try:
                raw_or = self._call_openrouter(prompt)
                return self._extract_json(raw_or)
            except Exception as e:
                errors.append(f"OpenRouter: {e}")

        if self.client:
            try:
                raw_gm = self._call_gemini(prompt, as_json=True)
                return self._extract_json(raw_gm)
            except Exception as e:
                errors.append(f"Gemini: {e}")

        raise RuntimeError("Live AI API failed (" + " | ".join(errors) + "). Check your API key or internet connection.")

    def _generate_google_tts_mp3(self, clean_text: str, lang_code: str, out_path: str) -> str:
        sentences = re.split(r"(?<=[.!?।۔])\s+", clean_text)
        chunks, buf = [], ""
        for s in sentences:
            if len(buf) + len(s) < 180:
                buf = f"{buf} {s}".strip()
            else:
                if buf:
                    chunks.append(buf)
                buf = s[:180]
        if buf:
            chunks.append(buf)
        if not chunks:
            chunks = [clean_text[:180]]

        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        with open(out_path, "wb") as f_out:
            for ch in chunks:
                q = urllib.parse.quote(ch)
                tts_url = f"https://translate.google.com/translate_tts?ie=UTF-8&q={q}&tl={lang_code}&client=tw-ob"
                r = requests.get(tts_url, headers=headers, timeout=15)
                if r.status_code == 200 and len(r.content) > 200:
                    f_out.write(r.content)
                time.sleep(0.15)

        if os.path.exists(out_path) and os.path.getsize(out_path) > 500:
            return out_path
        return ""

    def generate_ai_voiceover(
        self,
        script_text: str,
        voice_label: str,
        rate_percent: int = 0,
        out_path: str = "temp/ai_voiceover.mp3",
    ) -> str:
        os.makedirs(os.path.dirname(out_path) or "temp", exist_ok=True)
        voice_id = AI_VOICE_OPTIONS.get(voice_label, "en-US-ChristopherNeural")
        rate_str = f"{rate_percent:+d}%"
        clean_text = re.sub(r"\[.*?\]|\(.*?\)|[*#_]", "", script_text).strip()
        if not clean_text:
            raise ValueError("Script is empty! Cannot generate voiceover.")

        if voice_id in ("ur", "hi") or "Urdu" in voice_label or "Hindi" in voice_label:
            lang_code = "hi" if voice_id == "hi" else "ur"
            res_mp3 = self._generate_google_tts_mp3(clean_text, lang_code, out_path)
            if res_mp3:
                return res_mp3

        try:
            import edge_tts

            async def _run_tts():
                communicate = edge_tts.Communicate(clean_text, voice_id, rate=rate_str)
                await communicate.save(out_path)

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_run_tts())
            loop.close()
            if os.path.exists(out_path) and os.path.getsize(out_path) > 500:
                return out_path
        except Exception:
            pass

        res_en = self._generate_google_tts_mp3(clean_text, "en", out_path)
        if res_en:
            return res_en

        wav_fallback = out_path.rsplit(".", 1)[0] + ".wav"
        safe_txt = clean_text.replace("'", " ").replace('"', " ").replace("\n", " ")
        gender = "Female" if "Female" in voice_label else "Male"
        sapi_rate = max(-6, min(6, int(rate_percent / 5)))

        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"try {{ $s.SelectVoiceByHints('{gender}') }} catch {{}}; "
            f"$s.Rate = {sapi_rate}; "
            f"$s.SetOutputToWaveFile('{os.path.abspath(wav_fallback)}'); "
            f"$s.Speak('{safe_txt}'); $s.Dispose();"
        )
        subprocess.run(["powershell", "-Command", ps_cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return wav_fallback

    def get_trending_topics(self, niche: str, custom_query: str = "") -> list:
        from youtube_tracker import YouTubeTracker

        search_term = custom_query.strip() or niche.strip()
        if not search_term:
            raise ValueError("Please enter a niche or keyword to scan live internet trends.")

        tracker = YouTubeTracker()
        live_headlines = tracker.fetch_live_internet_trends(search_term, limit=6)
        live_context = "\n".join([f"- {h['title']} ({h['published']})" for h in live_headlines])

        prompt = f"""
        Convert these LIVE internet headlines for "{search_term}" into 5 viral YouTube video ideas.
        Live Headlines:
        {live_context or search_term}

        Return strictly valid JSON list:
        [
          {{
            "topic": "Catchy high-CTR YouTube title strictly about {search_term}",
            "viral_score": 96,
            "why_trending": "Live internet trend reason",
            "suggested_hook": "3-second scroll-stopping opening hook"
          }}
        ]
        """
        try:
            data = self._call_live_llm_json(prompt)
            if isinstance(data, list) and data:
                return data
        except Exception:
            if live_headlines:
                return [
                    {
                        "topic": h["title"][:75],
                        "viral_score": 95 - idx,
                        "why_trending": f"Live on Internet ({h['published']}) • {h['source']}",
                        "suggested_hook": f"Here is what nobody is telling you about {h['title'][:55]}...",
                    }
                    for idx, h in enumerate(live_headlines[:5])
                ]
            raise

        return []

    def generate_studio_package(
        self,
        topic: str,
        video_format: str,
        script_language: str,
        visual_style: str = "Dark Luxury / Moody Aesthetic",
        duration_hint: str = "Short Viral (30-60 sec)",
    ) -> dict:
        prompt = f"""
        You are an elite YouTube Storytelling Director.
        User Topic: "{topic}"
        Format: {video_format}
        Visual Style: {visual_style}
        Target Duration: {duration_hint}
        Spoken Language: {script_language}

        RULES:
        1. Write 100% originally and specifically about "{topic}". Never use generic filler.
        2. Generate 8 distinct, concrete Pixabay video search queries (2-3 simple English nouns each, e.g., "robot laboratory", "coding screen", "rainy window") that visually match each part of "{topic}".

        Return ONLY valid JSON:
        {{
          "hooks": ["hook 1", "hook 2", "hook 3"],
          "script": "Natural spoken narration ONLY in {script_language} directly about {topic} (no brackets or stage directions)",
          "title": "High-CTR English title under 60 chars",
          "description": "SEO description about {topic}",
          "pinned_comment": "Engaging question in {script_language}",
          "hashtags": ["#Tag1", "#Tag2", "#Tag3", "#Tag4", "#Tag5", "#Tag6"],
          "scenes": [
            {{"pixabay_query": "2-3 concrete English nouns", "animation_prompt": "Visual description"}}
          ],
          "analytics": {{
            "algorithm_push_score": 95,
            "hook_strength_score": 94,
            "ctr_prediction": "High (10.2%)",
            "why_algorithm_pushes": "Reason",
            "thumbnail_blueprint": "Thumbnail visual description",
            "thumbnail_text_overlay": "2-3 BOLD UPPERCASE WORDS",
            "best_posting_window": "7:00 PM - 10:00 PM PKT"
          }}
        }}
        """
        pkg = self._call_live_llm_json(prompt)
        if not isinstance(pkg, dict) or not pkg.get("script") or not pkg.get("scenes"):
            raise ValueError("AI returned an incomplete response. Please click Generate again.")
        return pkg

    def reedit_with_prompt(self, current_pkg: dict, user_instruction: str) -> dict:
        prompt = f"""
        Update this YouTube project JSON based on the user's edit instruction: "{user_instruction}"
        Current JSON: {json.dumps(current_pkg)}
        Return ONLY valid updated JSON keeping the exact same structure.
        """
        updated = self._call_live_llm_json(prompt)
        if isinstance(updated, dict) and "script" in updated:
            return updated
        raise ValueError("Could not apply AI edit. Please try rephrasing your instruction.")