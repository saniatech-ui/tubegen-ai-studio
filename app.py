import os
import glob
import time
import streamlit as st
from dotenv import load_dotenv
from ai_service import AIService, AI_VOICE_OPTIONS
from visual_engine import VisualEngine, THUMB_THEMES
from video_editor import VideoEditor
from supabase_service import SupabaseService
from youtube_tracker import YouTubeTracker

load_dotenv()

st.set_page_config(
    page_title="TubeGen AI Studio - Cloud SaaS Edition",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

SIZE_PRESETS = {
    "YouTube Shorts / Reels (9:16 - 1080x1920)": {"res": (1080, 1920), "shorts": True},
    "YouTube Long-Form HD (16:9 - 1920x1080)": {"res": (1920, 1080), "shorts": False},
    "Square Viral Post (1:1 - 1080x1080)": {"res": (1080, 1080), "shorts": False},
    "Portrait Feed (4:5 - 1080x1350)": {"res": (1080, 1350), "shorts": True},
}

VISUAL_STYLES = [
    "Dark Luxury / Moody Aesthetic",
    "Realistic Human / Cinematic (Google Flow Style)",
    "3D Cartoon / Pixar Story",
]

DURATION_MODES = [
    "Short Viral (30-60 sec)",
    "Medium Story (2-5 min)",
    "Long Documentary / Story (10-20 min)",
    "Extended Mega-Video (20-40+ min - Unlimited)",
]

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif; background-color: #090B10; color: #F4F4F6; }
    .stApp { background: radial-gradient(circle at top right, #141926 0%, #090B10 55%); }
    section[data-testid="stSidebar"] { background-color: #0D1017; border-right: 1px solid rgba(212, 175, 55, 0.22); }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(145deg, #111622 0%, #0C1018 100%);
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 16px !important;
        padding: 1.1rem 1.25rem !important;
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
    }

    .studio-badge {
        display: inline-block; padding: 4px 12px; border-radius: 999px;
        background: rgba(212, 175, 55, 0.14); border: 1px solid rgba(212, 175, 55, 0.45);
        color: #E8C766; font-size: 0.74rem; font-weight: 700; letter-spacing: 0.08em;
        text-transform: uppercase; margin-bottom: 6px;
    }
    .studio-title { font-size: 2.15rem; font-weight: 800; letter-spacing: -0.02em; color: #FFFFFF; margin: 0; line-height: 1.15; }
    .studio-title span { color: #D4AF37; }
    .studio-subtitle { color: #9CA3AF; font-size: 0.94rem; margin-top: 4px; margin-bottom: 1.1rem; }

    .metric-card {
        background: linear-gradient(145deg, #141927 0%, #0D111A 100%);
        border: 1px solid rgba(212, 175, 55, 0.28);
        border-radius: 14px; padding: 0.95rem 1.15rem;
    }
    .metric-label { font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.08em; color: #9CA3AF; font-weight: 600; }
    .metric-value { font-size: 1.65rem; font-weight: 800; color: #D4AF37; margin-top: 2px; }

    .shorts-preview-wrap video {
        max-height: 460px !important;
        width: auto !important;
        max-width: 100% !important;
        margin: 0 auto !important;
        display: block !important;
        border-radius: 14px !important;
        border: 1px solid rgba(212, 175, 55, 0.45) !important;
    }

    .stButton > button {
        background: linear-gradient(135deg, #D4AF37 0%, #B88E22 100%);
        color: #090B10; font-weight: 700; border: none; border-radius: 10px; padding: 0.58rem 1.25rem;
    }
    .stButton > button:hover { background: linear-gradient(135deg, #E6C352 0%, #CFA22C 100%); color: #090B10; }
    .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div {
        background-color: #0E121B !important; border: 1px solid rgba(255, 255, 255, 0.12) !important;
        color: #F4F4F6 !important; border-radius: 10px !important;
    }
</style>
""",
    unsafe_allow_html=True,
)


def _clear_temp_visuals():
    for pattern in ("temp/stock_*.mp4", "temp/scene_3d_*.jpg", "temp/norm_seg_*.mp4", "temp/merged_*.mp4"):
        for f in glob.glob(pattern):
            try:
                os.remove(f)
            except Exception:
                pass


def _reset_for_new_project():
    _clear_temp_visuals()
    st.session_state.topic = ""
    st.session_state.script_data = None
    st.session_state.selected_hook = ""
    st.session_state.audio_path = None
    st.session_state.bg_music_path = None
    st.session_state.visual_sources = []
    st.session_state.final_srt = None
    st.session_state.final_video = None
    st.session_state.cloud_video_url = ""
    st.session_state.split_shorts = []
    st.session_state.thumbnail_path = None
    st.session_state.current_project_id = None
    st.session_state.render_nonce = int(time.time())
    st.session_state["pending_page"] = "1. 1-Click AI Video & Trends"


defaults = {
    "auth_user": None,
    "active_page": "1. 1-Click AI Video & Trends",
    "topic": "",
    "video_format": "YouTube Shorts / Reels (9:16 - 1080x1920)",
    "visual_style": "Dark Luxury / Moody Aesthetic",
    "duration_mode": "Short Viral (30-60 sec)",
    "script_language": "English",
    "ai_voice_choice": list(AI_VOICE_OPTIONS.keys())[0],
    "ai_voice_speed": 0,
    "script_data": None,
    "selected_hook": "",
    "audio_path": None,
    "bg_music_path": None,
    "music_volume": 14,
    "add_subtle_sfx": True,
    "watermark_text": "@DarkAura_HQ",
    "thumb_theme": "Sovereign Gold & Obsidian",
    "visual_sources": [],
    "pixabay_search_results": [],
    "trending_list": [],
    "final_srt": None,
    "final_video": None,
    "cloud_video_url": "",
    "split_shorts": [],
    "thumbnail_path": None,
    "current_project_id": None,
    "render_nonce": 1,
    "yt_handle": "@DarkAura_HQ",
    "yt_api_key": "",
    "yt_stats": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def render_auth_screen(sb: SupabaseService):
    _, mid, _ = st.columns([1, 1.35, 1])
    with mid:
        st.write("")
        st.write("")
        with st.container(border=True):
            st.markdown('<div class="studio-badge">Cloud SaaS Edition • Phase 1</div>', unsafe_allow_html=True)
            st.markdown('<h1 class="studio-title">TubeGen <span>AI Studio</span></h1>', unsafe_allow_html=True)
            st.caption("Sign in to access your cloud AI video workspace, synced storage bucket, and creator history.")

            tab_login, tab_signup = st.tabs(["Sign In", "Create Free Account"])
            with tab_login:
                l_email = st.text_input("Email Address", key="l_email", placeholder="you@example.com")
                l_pass = st.text_input("Password", type="password", key="l_pass")
                if st.button("Sign In to Workspace", use_container_width=True):
                    try:
                        user_obj = sb.sign_in(l_email, l_pass)
                        st.session_state.auth_user = user_obj
                        st.rerun()
                    except Exception as e:
                        st.error(f"Login Failed: {e}")

            with tab_signup:
                s_email = st.text_input("Email Address", key="s_email", placeholder="you@example.com")
                s_pass = st.text_input("Password (Min 6 characters)", type="password", key="s_pass")
                if st.button("Create Account & Launch Studio", use_container_width=True):
                    try:
                        user_obj = sb.sign_up(s_email, s_pass)
                        if user_obj.get("tokens"):
                            st.session_state.auth_user = user_obj
                            st.rerun()
                        else:
                            st.success("Account created! Please check your email or Sign In tab.")
                    except Exception as e:
                        st.error(f"Signup Failed: {e}")


def main():
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    openrouter_key = os.getenv("OPENROUTER_API_KEY", "")
    pixabay_key = os.getenv("PIXABAY_API_KEY", "")

    if (not gemini_key and not openrouter_key) or not pixabay_key:
        st.error("Missing API keys in .env!")
        st.stop()

    try:
        sb = SupabaseService()
    except Exception as e:
        st.error(f"Supabase Config Error: {e}")
        st.stop()

    if not st.session_state.auth_user:
        render_auth_screen(sb)
        return

    if "pending_page" in st.session_state:
        st.session_state.active_page = st.session_state.pop("pending_page")

    user = st.session_state.auth_user
    user_id = user["user_id"]
    tokens = user.get("tokens")

    ai_service = AIService(api_key=gemini_key)
    visual_engine = VisualEngine(pixabay_api_key=pixabay_key)
    video_editor = VideoEditor()

    with st.sidebar:
        st.markdown('<div class="studio-badge">SaaS Cloud v4.0</div>', unsafe_allow_html=True)
        st.markdown("### TubeGen AI Studio")
        st.caption(f"Account: **{user['email']}**")

        if st.button("+ Start New Video Project", use_container_width=True):
            _reset_for_new_project()
            st.rerun()

        st.divider()

        nav_options = [
            "1. 1-Click AI Video & Trends",
            "2. Voice (AI / Own) & Visuals",
            "3. Render, Shorts Split & Re-Edit",
            "4. Channel Tracker & Viral Coach",
            "5. Cloud Video Library",
        ]
        st.radio("STUDIO WORKSPACE", nav_options, key="active_page")

        st.divider()
        st.markdown("**Active Pipeline**")
        st.write(f"{'[Done]' if st.session_state.script_data else '[ ]'} Script & SEO Metadata")
        st.write(f"{'[Done]' if st.session_state.audio_path else '[ ]'} Voiceover (AI or Own)")
        st.write(f"{'[Done]' if st.session_state.visual_sources else '[ ]'} Video Clips ({len(st.session_state.visual_sources)})")
        st.write(f"{'[Done]' if st.session_state.final_video else '[ ]'} Cloud MP4 & Thumbnail")

        st.divider()
        if st.button("Sign Out", use_container_width=True):
            st.session_state.auth_user = None
            st.rerun()

    st.markdown('<div class="studio-badge">Cloud-Synced AI Video SaaS</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="studio-title">TubeGen <span>AI Studio</span></h1>', unsafe_allow_html=True)
    st.markdown(
        '<p class="studio-subtitle">Generate custom AI scripts, fetch topic-matched Pixabay clips, render HD videos, and sync everything to your Supabase Cloud Library.</p>',
        unsafe_allow_html=True,
    )

    page = st.session_state.active_page
    preset_keys = list(SIZE_PRESETS.keys())

    # PAGE 1: 1-CLICK AUTO-PILOT AI VIDEO & LIVE TRENDS
    if page == "1. 1-Click AI Video & Trends":
        with st.container(border=True):
            st.subheader("One-Prompt Video Generator (Topic -> Live AI -> Cloud Sync)")
            p1, p2 = st.columns([2.2, 1.2])
            with p1:
                topic_input = st.text_area(
                    "Enter Video Topic or Story Idea",
                    value=st.session_state.topic,
                    height=95,
                    placeholder="e.g., How Silent People Read Anyone in 5 Seconds...",
                )
            with p2:
                st.session_state.visual_style = st.selectbox(
                    "Visual Mood / Thumbnail Style",
                    VISUAL_STYLES,
                    index=VISUAL_STYLES.index(st.session_state.visual_style),
                )
                st.session_state.duration_mode = st.selectbox(
                    "Target Duration",
                    DURATION_MODES,
                    index=DURATION_MODES.index(st.session_state.duration_mode),
                )

            c1, c2, c3 = st.columns([1.4, 1, 1.4])
            with c1:
                curr_idx = preset_keys.index(st.session_state.video_format) if st.session_state.video_format in preset_keys else 0
                st.session_state.video_format = st.selectbox("Video Aspect Ratio", preset_keys, index=curr_idx)
            with c2:
                st.session_state.script_language = st.selectbox(
                    "Language",
                    ["English", "Roman Urdu"],
                    index=0 if st.session_state.script_language == "English" else 1,
                )
            with c3:
                st.session_state.ai_voice_choice = st.selectbox(
                    "AI Voice (for 1-Click Mode)",
                    list(AI_VOICE_OPTIONS.keys()),
                    index=list(AI_VOICE_OPTIONS.keys()).index(st.session_state.ai_voice_choice),
                )

            btn_c1, btn_c2 = st.columns([1.3, 1.3])
            with btn_c1:
                gen_script_only = st.button("Step 1: Generate AI Script & Scene Queries", use_container_width=True)
            with btn_c2:
                autopilot_btn = st.button("1-Click Auto-Pilot: Render & Sync to Cloud", use_container_width=True)

            if gen_script_only or autopilot_btn:
                if not topic_input.strip():
                    st.warning("Pehle apna topic ya story prompt likhein!")
                else:
                    try:
                        _clear_temp_visuals()
                        st.session_state.visual_sources = []
                        st.session_state.final_video = None
                        st.session_state.topic = topic_input.strip()
                        st.session_state.render_nonce = int(time.time())
                        preset = SIZE_PRESETS[st.session_state.video_format]

                        with st.spinner("1/4 - Live AI writing custom script & scene queries..."):
                            pkg = ai_service.generate_studio_package(
                                st.session_state.topic,
                                st.session_state.video_format,
                                st.session_state.script_language,
                                st.session_state.visual_style,
                                st.session_state.duration_mode,
                            )
                            st.session_state.script_data = pkg
                            hooks = pkg.get("hooks", [])
                            st.session_state.selected_hook = hooks[0] if hooks else ""
                            proj_id = sb.save_cloud_project(
                                user_id=user_id,
                                topic=st.session_state.topic,
                                video_format=st.session_state.video_format,
                                language_mode=st.session_state.script_language,
                                script_data=pkg,
                                session_tokens=tokens,
                            )
                            st.session_state.current_project_id = proj_id

                        if autopilot_btn:
                            tag = f"{proj_id or 'vid'}_{st.session_state.render_nonce}"
                            with st.spinner("2/4 - Generating AI Voiceover..."):
                                ai_aud = ai_service.generate_ai_voiceover(
                                    pkg.get("script", st.session_state.topic),
                                    st.session_state.ai_voice_choice,
                                    rate_percent=st.session_state.ai_voice_speed,
                                    out_path=f"temp/ai_voice_{tag}.mp3",
                                )
                                st.session_state.audio_path = ai_aud

                            with st.spinner("3/4 - Downloading Topic-Matched Pixabay Clips..."):
                                kws = [s.get("pixabay_query", st.session_state.topic) for s in pkg.get("scenes", [])]
                                st.session_state.visual_sources = visual_engine.fetch_stock_videos(
                                    kws,
                                    is_shorts=preset["shorts"],
                                )

                            with st.spinner("4/4 - Rendering HD Video & Uploading to Supabase Cloud..."):
                                srt_path = video_editor.generate_subtitles(
                                    audio_path=st.session_state.audio_path,
                                    project_tag=tag,
                                    fallback_script=pkg.get("script", st.session_state.topic),
                                )
                                final_mp4 = video_editor.create_video(
                                    audio_path=st.session_state.audio_path,
                                    visual_paths=st.session_state.visual_sources,
                                    srt_path=srt_path,
                                    resolution=preset["res"],
                                    bg_music_path=st.session_state.bg_music_path,
                                    music_volume=st.session_state.music_volume / 100.0,
                                    watermark_text=st.session_state.watermark_text,
                                    add_subtle_sfx=st.session_state.add_subtle_sfx,
                                    project_tag=tag,
                                )
                                thumb_path = visual_engine.generate_thumbnail(
                                    title=pkg.get("title", st.session_state.topic),
                                    blueprint=pkg.get("analytics", {}).get("thumbnail_blueprint", ""),
                                    project_tag=tag,
                                    overlay_text=pkg.get("analytics", {}).get("thumbnail_text_overlay", ""),
                                    thumb_size=(1280, 720),
                                    theme_name=st.session_state.thumb_theme,
                                    visual_style=st.session_state.visual_style,
                                )
                                vid_url = sb.upload_media_file(user_id, final_mp4, folder="videos", session_tokens=tokens)
                                thm_url = sb.upload_media_file(user_id, thumb_path, folder="thumbnails", session_tokens=tokens)
                                sb.update_cloud_exports(proj_id, vid_url, thm_url, session_tokens=tokens)

                                st.session_state.final_srt = srt_path
                                st.session_state.final_video = final_mp4
                                st.session_state.cloud_video_url = vid_url
                                st.session_state.thumbnail_path = thumb_path

                            st.success("Video rendered & synced to Supabase Cloud! View it in Step 3 or Cloud Video Library.")
                        else:
                            st.success(f"AI Script saved to Cloud ({ai_service.active_engine_used})!")
                    except Exception as e:
                        st.error(f"Error: {e}")

        if st.session_state.script_data:
            data = st.session_state.script_data
            nonce = st.session_state.render_nonce
            col_l, col_r = st.columns([1.25, 1])
            with col_l:
                with st.container(border=True):
                    st.subheader("Narration Script")
                    st.session_state.script_data["script"] = st.text_area(
                        "Script:",
                        value=data.get("script", ""),
                        height=210,
                        key=f"scr_box_{nonce}",
                    )
            with col_r:
                with st.container(border=True):
                    st.subheader("SEO Title & Metadata")
                    st.session_state.script_data["title"] = st.text_input("Title", value=data.get("title", ""), key=f"ttl_box_{nonce}")
                    st.session_state.script_data["pinned_comment"] = st.text_input("Pinned Comment", value=data.get("pinned_comment", ""), key=f"pin_box_{nonce}")
                    edited_tags = st.text_input("Hashtags", value=" ".join(data.get("hashtags", [])), key=f"tag_box_{nonce}")
                    st.session_state.script_data["hashtags"] = edited_tags.split()

    # PAGE 2: VOICE & VISUAL SCENES EDITOR
    elif page == "2. Voice (AI / Own) & Visuals":
        os.makedirs("temp", exist_ok=True)
        with st.container(border=True):
            st.subheader("Step 2A - Voiceover (AI or Own)")
            vt1, vt2, vt3 = st.tabs(["AI Voice (Unlimited)", "Upload My Audio", "Background Music"])
            with vt1:
                av1, av2 = st.columns([1.6, 1])
                with av1:
                    st.session_state.ai_voice_choice = st.selectbox(
                        "Select AI Voice Actor",
                        list(AI_VOICE_OPTIONS.keys()),
                        index=list(AI_VOICE_OPTIONS.keys()).index(st.session_state.ai_voice_choice),
                        key="tab_ai_voice",
                    )
                with av2:
                    st.session_state.ai_voice_speed = st.slider("Voice Speed (%)", -20, 25, st.session_state.ai_voice_speed)
                if st.button("Generate AI Voiceover"):
                    script_txt = (st.session_state.script_data or {}).get("script", st.session_state.topic)
                    if script_txt:
                        with st.spinner("Generating AI voiceover..."):
                            out_v = ai_service.generate_ai_voiceover(
                                script_txt,
                                st.session_state.ai_voice_choice,
                                rate_percent=st.session_state.ai_voice_speed,
                                out_path=f"temp/ai_voice_{int(time.time())}.mp3",
                            )
                            st.session_state.audio_path = out_v
                        st.audio(out_v)
            with vt2:
                up_audio = st.file_uploader("Upload voice (.mp3, .wav, .m4a)", type=["mp3", "wav", "m4a"])
                if up_audio is not None:
                    aud_path = os.path.join("temp", up_audio.name)
                    with open(aud_path, "wb") as f:
                        f.write(up_audio.getbuffer())
                    st.session_state.audio_path = aud_path
                    st.success(f"Loaded: {up_audio.name}")
            with vt3:
                up_music = st.file_uploader("Upload background music (.mp3/.wav)", type=["mp3", "wav"])
                if up_music is not None:
                    mus_path = os.path.join("temp", f"bg_{up_music.name}")
                    with open(mus_path, "wb") as f:
                        f.write(up_music.getbuffer())
                    st.session_state.bg_music_path = mus_path
                st.session_state.music_volume = st.slider("Music Volume (%)", 5, 45, st.session_state.music_volume)

        with st.container(border=True):
            st.subheader("Step 2B - Active Video Scenes (Remove or Replace)")
            sc1, sc2 = st.columns(2)
            with sc1:
                if st.button("Fetch Fresh Pixabay Clips", use_container_width=True):
                    _clear_temp_visuals()
                    preset = SIZE_PRESETS[st.session_state.video_format]
                    scenes = (st.session_state.script_data or {}).get("scenes", [])
                    kws = [s.get("pixabay_query", st.session_state.topic or "cinematic") for s in scenes] or [st.session_state.topic or "cinematic"] * 8
                    with st.spinner("Downloading fresh Pixabay clips..."):
                        st.session_state.visual_sources = visual_engine.fetch_stock_videos(kws, is_shorts=preset["shorts"])
                    st.rerun()
            with sc2:
                if st.button("Clear All Scenes", use_container_width=True):
                    _clear_temp_visuals()
                    st.session_state.visual_sources = []
                    st.rerun()

            if st.session_state.visual_sources:
                cols = st.columns(4)
                for idx, v_src in enumerate(list(st.session_state.visual_sources)):
                    with cols[idx % 4]:
                        st.markdown(f"**Scene #{idx + 1}**")
                        if os.path.exists(v_src):
                            st.video(v_src)
                        if st.button("Remove Scene", key=f"rm_sc_{idx}_{os.path.basename(v_src)}", use_container_width=True):
                            st.session_state.visual_sources.pop(idx)
                            st.rerun()

        with st.container(border=True):
            st.subheader("Step 2C - Search Pixabay (Use 2-3 Short English Keywords)")
            px1, px2, px3 = st.columns([2.2, 1, 1])
            with px1:
                px_q = st.text_input("Search Pixabay", placeholder="e.g., robot laboratory, dark city, chess...")
            with px2:
                px_or = st.selectbox("Orientation", ["vertical", "horizontal", "all"])
            with px3:
                st.write("")
                st.write("")
                if st.button("Search Pixabay", use_container_width=True):
                    st.session_state.pixabay_search_results = visual_engine.search_pixabay_library(px_q, orientation=px_or, per_page=6)

            if st.session_state.pixabay_search_results:
                g_cols = st.columns(3)
                for idx, item in enumerate(st.session_state.pixabay_search_results):
                    with g_cols[idx % 3]:
                        st.video(item["video_url"])
                        if st.button("+ Add Scene", key=f"add_px_{item['id']}_{idx}", use_container_width=True):
                            saved = visual_engine.download_single_clip(item["video_url"], f"added_{item['id']}_{int(time.time())}")
                            st.session_state.visual_sources.append(saved)
                            st.rerun()

    # PAGE 3: RENDER & CLOUD UPLOAD
    elif page == "3. Render, Shorts Split & Re-Edit":
        pkg = st.session_state.script_data or {}
        analytics = pkg.get("analytics", {})
        tag = f"{st.session_state.current_project_id or 'vid'}_{int(time.time())}"
        preset = SIZE_PRESETS[st.session_state.video_format]

        with st.container(border=True):
            st.subheader(f"Render & Upload to Cloud ({len(st.session_state.visual_sources)} Scenes)")
            e1, e2, e3 = st.columns([1.4, 1.1, 1])
            with e1:
                curr_idx = preset_keys.index(st.session_state.video_format) if st.session_state.video_format in preset_keys else 0
                st.session_state.video_format = st.selectbox("Output Video Size", preset_keys, index=curr_idx)
                preset = SIZE_PRESETS[st.session_state.video_format]
            with e2:
                st.session_state.thumb_theme = st.selectbox(
                    "Thumbnail Theme",
                    list(THUMB_THEMES.keys()),
                    index=list(THUMB_THEMES.keys()).index(st.session_state.thumb_theme),
                )
            with e3:
                st.session_state.watermark_text = st.text_input("Watermark", value=st.session_state.watermark_text)

            if st.button("Render HD Video & Sync to Supabase Cloud", use_container_width=True):
                if not st.session_state.audio_path or not st.session_state.visual_sources:
                    st.error("Voiceover aur kam az kam 1 scene clip zaroori hai!")
                else:
                    for old_seg in glob.glob("temp/norm_seg_*.mp4") + glob.glob("temp/merged_*.mp4"):
                        try:
                            os.remove(old_seg)
                        except Exception:
                            pass
                    with st.spinner("Rendering video & uploading to Supabase Storage..."):
                        srt_path = video_editor.generate_subtitles(
                            audio_path=st.session_state.audio_path,
                            project_tag=tag,
                            fallback_script=pkg.get("script", st.session_state.topic),
                        )
                        final_mp4 = video_editor.create_video(
                            audio_path=st.session_state.audio_path,
                            visual_paths=st.session_state.visual_sources,
                            srt_path=srt_path,
                            resolution=preset["res"],
                            bg_music_path=st.session_state.bg_music_path,
                            music_volume=st.session_state.music_volume / 100.0,
                            watermark_text=st.session_state.watermark_text,
                            add_subtle_sfx=st.session_state.add_subtle_sfx,
                            project_tag=tag,
                        )
                        thumb_path = visual_engine.generate_thumbnail(
                            title=pkg.get("title", st.session_state.topic),
                            blueprint=analytics.get("thumbnail_blueprint", ""),
                            project_tag=tag,
                            overlay_text=analytics.get("thumbnail_text_overlay", ""),
                            thumb_size=(1280, 720),
                            theme_name=st.session_state.thumb_theme,
                            visual_style=st.session_state.visual_style,
                        )
                        vid_url = sb.upload_media_file(user_id, final_mp4, folder="videos", session_tokens=tokens)
                        thm_url = sb.upload_media_file(user_id, thumb_path, folder="thumbnails", session_tokens=tokens)
                        if st.session_state.current_project_id:
                            sb.update_cloud_exports(st.session_state.current_project_id, vid_url, thm_url, session_tokens=tokens)

                        st.session_state.final_srt = srt_path
                        st.session_state.final_video = final_mp4
                        st.session_state.cloud_video_url = vid_url
                        st.session_state.thumbnail_path = thumb_path
                    st.success("Rendered & synced to Supabase Cloud!")

        if st.session_state.final_video and os.path.exists(st.session_state.final_video):
            cv, ct = st.columns([0.95, 1.35])
            with cv:
                with st.container(border=True):
                    st.subheader("Final Video")
                    st.video(st.session_state.final_video)
                    if st.session_state.cloud_video_url:
                        st.text_input("Cloud CDN Video URL", value=st.session_state.cloud_video_url)
                    with open(st.session_state.final_video, "rb") as vf:
                        st.download_button("Download MP4", vf, file_name="TubeGen_Cloud.mp4", mime="video/mp4")
            with ct:
                with st.container(border=True):
                    st.subheader("Thumbnail")
                    if st.session_state.thumbnail_path and os.path.exists(st.session_state.thumbnail_path):
                        st.image(st.session_state.thumbnail_path, use_container_width=True)

    # PAGE 4: LIVE YOUTUBE CHANNEL TRACKER
    elif page == "4. Channel Tracker & Viral Coach":
        with st.container(border=True):
            st.subheader("YouTube Channel Tracker")
            yc1, yc2 = st.columns([2, 1])
            with yc1:
                st.session_state.yt_handle = st.text_input("Channel Handle", value=st.session_state.yt_handle)
            with yc2:
                st.write("")
                st.write("")
                if st.button("Sync Channel", use_container_width=True):
                    tracker = YouTubeTracker()
                    st.session_state.yt_stats = tracker.fetch_channel_stats(st.session_state.yt_handle)

        if st.session_state.yt_stats:
            stats = st.session_state.yt_stats
            m1, m2, m3 = st.columns(3)
            with m1:
                st.markdown(f'<div class="metric-card"><div class="metric-label">Channel</div><div class="metric-value" style="font-size:1.15rem;">{stats.get("channel_name", "")}</div></div>', unsafe_allow_html=True)
            with m2:
                st.markdown(f'<div class="metric-card"><div class="metric-label">Subscribers</div><div class="metric-value">{stats.get("subscribers", 0):,}</div></div>', unsafe_allow_html=True)
            with m3:
                st.markdown(f'<div class="metric-card"><div class="metric-label">Total Views</div><div class="metric-value">{stats.get("total_views", 0):,}</div></div>', unsafe_allow_html=True)

    # PAGE 5: CLOUD VIDEO LIBRARY (POSTGRESQL + STORAGE BUCKET)
    elif page == "5. Cloud Video Library":
        try:
            projects = sb.get_user_projects(user_id, session_tokens=tokens)
        except Exception as e:
            st.error(f"Could not load cloud projects: {e}")
            projects = []

        with st.container(border=True):
            st.subheader(f"My Supabase Cloud Video Library ({len(projects)} Videos)")
            st.caption("Yeh saari videos aur scripts aapke cloud account mein safe hain—kisi bhi device se login karke access karein.")

        if not projects:
            st.info("Abhi aapke cloud account mein koi video nahi hai. Step 1 par ja kar pehli video banayein!")
        else:
            grid_cols = st.columns(3)
            for idx, proj in enumerate(projects):
                with grid_cols[idx % 3]:
                    with st.container(border=True):
                        if proj.get("video_url"):
                            st.video(proj["video_url"])
                        elif proj.get("thumbnail_url"):
                            st.image(proj["thumbnail_url"], use_container_width=True)

                        st.markdown(f"**{(proj.get('title') or proj.get('topic') or 'Untitled')[:55]}**")
                        st.caption(f"{(proj.get('video_format') or '').split('(')[0].strip()}")

                        with st.expander("View Script & Cloud URL"):
                            st.text_area("Script", value=proj.get("script", ""), height=100, key=f"cld_scr_{proj['id']}")
                            if proj.get("video_url"):
                                st.text_input("Public MP4 Link", value=proj["video_url"], key=f"cld_url_{proj['id']}")

                        b1, b2 = st.columns(2)
                        with b1:
                            if st.button("Load to Studio", key=f"ld_cld_{proj['id']}", use_container_width=True):
                                st.session_state.current_project_id = proj["id"]
                                st.session_state.topic = proj.get("topic", "")
                                st.session_state.script_data = {
                                    "title": proj.get("title", ""),
                                    "script": proj.get("script", ""),
                                }
                                st.session_state["pending_page"] = "2. Voice (AI / Own) & Visuals"
                                st.rerun()
                        with b2:
                            if st.button("Delete", key=f"del_cld_{proj['id']}", use_container_width=True):
                                sb.delete_cloud_project(proj["id"], session_tokens=tokens)
                                st.rerun()


if __name__ == "__main__":
    main()