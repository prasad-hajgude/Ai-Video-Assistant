# AI Video Assistant

Transcribe YouTube videos or uploaded audio/video files, generate summaries, extract action items, key decisions, and open questions, and chat with the transcript via RAG.

## 1. Run Locally

### Prerequisites
- Python 3.10+ (tested on 3.11)
- [FFmpeg](https://ffmpeg.org/download.html) installed and on your `PATH`

### Setup
```bash
cd "C:\Users\PRASAD\Desktop\ai-video-assistant"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file (see `.env.example`):
```env
MISTRAL_API_KEY=your_mistral_api_key
SARVAM_API_KEY=your_sarvam_api_key   # optional, only for hinglish mode
WHISPER_MODEL=small                  # tiny | base | small
```

Run the Streamlit app:
```bash
streamlit run app.py
```

---

## 2. Push to GitHub

1. Create a new empty repository on GitHub (e.g., `ai-video-assistant`).
2. Push from this folder:
```bash
git remote add origin https://github.com/<your-username>/ai-video-assistant.git
git branch -M main
git push -u origin main
```

---

## 3. Deploy on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Click **New app** and select:
   - **Repository**: `<your-username>/ai-video-assistant`
   - **Branch**: `main`
   - **Main file path**: `app.py`
3. Open **Advanced settings → Secrets** and add:
```toml
MISTRAL_API_KEY = "your_mistral_api_key"
SARVAM_API_KEY = "your_sarvam_api_key"
WHISPER_MODEL = "tiny"
```
> Tip: Use `WHISPER_MODEL = "tiny"` or `"base"` on Streamlit Community Cloud's free tier to stay within memory limits. `packages.txt` automatically installs `ffmpeg` on Linux.
4. Click **Deploy**.
