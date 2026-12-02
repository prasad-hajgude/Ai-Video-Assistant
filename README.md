# AI Video Assistant

An AI-powered meeting & video intelligence app built with **Streamlit**, **LangChain (LCEL)**, **OpenAI Whisper**, **Sarvam AI**, **Mistral AI**, and **ChromaDB**.

Paste a **YouTube URL** or upload a **video/audio file** (`.mp4`, `.mp3`, `.wav`, `.m4a`, `.mov`, `.mkv`, `.webm`) to generate:
- Full English or Hinglish-to-English transcript
- Concise session title & bullet-point summary
- Extracted **Action Items**, **Key Decisions**, and **Open Questions**
- Interactive **RAG Q&A Chat** grounded in the transcript

---

## Tech Stack
- **UI:** Streamlit
- **Audio / Video:** `yt-dlp`, `youtube-transcript-api` (cloud fallback), `pydub`, `ffmpeg`
- **Speech-to-Text:** OpenAI Whisper (English) & Sarvam AI `saaras:v2.5` (Hinglish → English)
- **LLM & Orchestration:** Mistral AI (`mistral-small-latest`) + LangChain LCEL
- **Vector Store & Embeddings:** ChromaDB + HuggingFace `all-MiniLM-L6-v2`

---

## 1. Run Locally (Windows / macOS / Linux)

### Prerequisites
- **Python 3.10+** (tested on Python 3.11)
- **FFmpeg** installed and available on your `PATH`
- **Mistral API Key** with an active plan/Experiment tier at [console.mistral.ai](https://console.mistral.ai) *(Billing / Subscription must be activated, otherwise Mistral returns HTTP 402)*
- **Sarvam API Key** *(optional, only required for `hinglish` mode)* from [dashboard.sarvam.ai](https://dashboard.sarvam.ai)

### Installation & Launch
```powershell
cd "C:\Users\PRASAD\Desktop\ai-video-assistant"
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file (see `.env.example` — never commit `.env` to GitHub):
```env
MISTRAL_API_KEY=your_mistral_api_key_here
SARVAM_API_KEY=your_sarvam_api_key_here
WHISPER_MODEL=tiny
SARVAM_STT_MODEL=saaras:v2.5
```

Start the Streamlit web app:
```powershell
.\.venv\Scripts\streamlit.exe run app.py
```
Then open `http://localhost:8501` in your browser.

*(Optional CLI mode: `.\.venv\Scripts\python.exe main.py`)*

---

## 2. Deploy to GitHub

```powershell
git status
git add .
git commit -m "Update AI Video Assistant"
git push -u origin main
```

---

## 3. Deploy on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and click **Create app**.
2. Select:
   - **Repository:** `prasad-hajgude/Ai-Video-Assistant`
   - **Branch:** `main`
   - **Main file path:** `app.py`
3. Open **Advanced settings** before deploying:
   - **Python version:** `3.11`
   - **Secrets** (TOML format — values must be inside double quotes):
     ```toml
     MISTRAL_API_KEY = "your_mistral_api_key_here"
     SARVAM_API_KEY = "your_sarvam_api_key_here"
     WHISPER_MODEL = "tiny"
     ```
4. Click **Deploy**.
   - `packages.txt` automatically installs `ffmpeg` on Linux.
   - `requirements.txt` includes `audioop-lts` for Python 3.13/3.14 compatibility and `youtube-transcript-api` as a fallback if YouTube blocks cloud audio downloads.

---

## Troubleshooting
- **Mistral `HTTP 402` (`billing_no_api_budget_configured`):** Your Mistral key exists, but no API plan/budget is enabled yet. Visit [console.mistral.ai](https://console.mistral.ai) → **Billing / Subscription** and activate the Experiment (Free) or paid plan.
- **YouTube `HTTP 403: Forbidden` on Streamlit Cloud:** YouTube sometimes blocks shared cloud IPs. The app automatically falls back to YouTube captions when available; for videos without captions, use **Or Upload Audio / Video** in the sidebar.
- **Streamlit Secrets `invalid format`:** Secrets must use TOML quotes (`KEY = "value"`), not `.env` syntax (`KEY=value`).
