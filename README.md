# 🎬 TubeGen AI Studio

> **Automated Faceless YouTube Video Creation & Monetization Studio** powered by Google Gemini 2.5 Flash, Local Whisper AI, Pixabay Videos API, Pollinations 3D AI, and MoviePy.

---

## 🌟 Overview

**TubeGen AI Studio** is a complete, modular, portfolio-ready Python web application built using **Streamlit**. It streamlines the entire pipeline of creating high-retention, faceless YouTube videos (YouTube Shorts 9:16 or Long Videos 16:9) in English or Roman Urdu.

### Core Features

1. **Script & SEO Generator (`ai_service.py`)**:
   - Powered by the official Google GenAI SDK (`google-genai`) using `gemini-2.5-flash`.
   - Generates natural spoken scripts, viral YouTube titles, SEO descriptions, hashtags, and scene-by-scene visual keywords/prompts.
   - Automatically generates eye-catching 3D Pixar/Disney style YouTube thumbnails.

2. **User Voiceover Input & Transcription (`video_editor.py`)**:
   - Allows users to upload their own recorded voiceover (`.mp3` or `.wav`) to ensure 100% original, copyright-safe, and monetization-ready channels.
   - Transcribes audio locally using `openai-whisper` (base model) with precise word/segment timestamps.
   - Generates downloadable `.srt` subtitle files and burned-in stylized captions on the video.

3. **Dual Visual Modes (`visual_engine.py`)**:
   - **Mode A (Stock Videos)**: Fetches relevant HD stock videos using the Pixabay Videos API (`https://pixabay.com/api/videos/`).
   - **Mode B (3D Animation Style)**: Generates high-quality 3D Pixar/Disney style scene images using Pollinations.ai (`https://image.pollinations.ai/prompt/{encoded_prompt}`), applying smooth Ken Burns zoom/pan camera motion using MoviePy.

4. **One-Click Auto Video Editor (`video_editor.py`)**:
   - Combines visuals, voiceover audio, burned-in captions, and smooth transitions into a broadcast-ready `final_video.mp4`.

---

## 🛠️ Project Structure

```text
TubeGen-AI-Studio/
├── app.py                 # Streamlit multi-tab user interface
├── ai_service.py          # Gemini 2.5 Flash Script & SEO & Thumbnail generator
├── visual_engine.py       # Pixabay Stock Video & Pollinations 3D Image engine
├── video_editor.py        # Whisper transcription & MoviePy auto video editor
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variables template
└── README.md              # Project documentation
```

---

## 🚀 Installation & Quick Start

### 1. Clone or Navigate to the Workspace
Ensure you are in the project folder:
```bash
cd TubeGen-AI-Studio
```

### 2. Install Dependencies
Install all required Python libraries via pip:
```bash
python -m pip install -r requirements.txt
```
*(Note: FFmpeg must be installed on your system for MoviePy video rendering. On Windows, you can install via `winget install Gyan.FFmpeg` or `choco install ffmpeg`).*

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and add your API keys:
```bash
cp .env.example .env
```
Open `.env` and fill in:
- `GEMINI_API_KEY`: Get your free key from [Google AI Studio](https://aistudio.google.com/)
- `PIXABAY_API_KEY`: Get your free key from [Pixabay API Docs](https://pixabay.com/api/docs/)

### 4. Run the Streamlit App
Launch the web application:
```bash
streamlit run app.py
```
Open your browser at `http://localhost:8501`.

---

## 💡 How to Use

1. **Step 1 (Script & SEO)**: Enter your topic, select language (**English** or **Roman Urdu**), and format (**YouTube Shorts** or **Long Video**). Click **Generate Script & SEO Package**.
2. **Step 2 (Voiceover)**: Upload your voiceover `.mp3` or `.wav` file. Click **Run Local Whisper Transcription** to generate captions and `.srt`.
3. **Step 3 (Visual Engine)**: Choose **Stock Videos** (Pixabay) or **3D Animation Style** (Pollinations.ai). Click **Fetch / Generate Visual Assets**.
4. **Step 4 (Auto Editor)**: Review your assets, click **Render Final Video**, and download your ready-to-upload `final_video.mp4` and `.srt` subtitles!

---

## 🛡️ License
MIT License - Built for portfolio and production use.
