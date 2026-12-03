# AI Video Assistant

An AI-powered meeting & video intelligence app built with **Streamlit**, **LangChain (LCEL)**, **OpenAI Whisper**, **Sarvam AI**, **Groq / Google Gemini / Mistral**, and **ChromaDB**.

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
- **LLM & Orchestration:** LangChain LCEL with **Groq (`openai/gpt-oss-120b`)**, **Google Gemini (`gemini-3.5-flash-lite`)**, or **Mistral (`mistral-small-latest`)**
- **Vector Store & Embeddings:** ChromaDB + HuggingFace `all-MiniLM-L6-v2`

---

## 1. Get a 100% Free LLM API Key (No Credit Card Required)
Pick either free option:
- **Groq (Recommended Free):** Sign in at [console.groq.com/keys](https://console.groq.com/keys) → **Create API Key** → copy key (`gsk_...`).
- **Google Gemini (Free):** Sign in at [aistudio.google.com/apikey](https://aistudio.google.com/apikey) → **Create API key** → copy key (`AIza...`).
- *(Optional)* **Mistral:** Requires activating the Experiment/paid plan under **Billing** at [console.mistral.ai](https://console.mistral.ai).
- *(Optional for Hinglish mode)* **Sarvam AI:** Get key at [dashboard.sarvam.ai](https://dashboard.sarvam.ai).

---

## 2. Run Locally (Windows / macOS / Linux)

```powershell
cd "C:\Users\PRASAD\Desktop\ai-video-assistant"
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file (see `.env.example` — never commit `.env` to GitHub):
```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_free_groq_key_here
SARVAM_API_KEY=your_sarvam_api_key_here
WHISPER_MODEL=tiny
```

Start the Streamlit web app:
```powershell
.\.venv\Scripts\streamlit.exe run app.py
```
Then open `http://localhost:8501` in your browser.

---

## 3. Deploy on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and click **Create app**.
2. Select:
   - **Repository:** `prasad-hajgude/Ai-Video-Assistant`
   - **Branch:** `main`
   - **Main file path:** `app.py`
3. Open **Advanced settings** → set **Python version** to `3.11` → add **Secrets** (TOML format with double quotes):
   ```toml
   LLM_PROVIDER = "groq"
   GROQ_API_KEY = "your_free_groq_key_here"
   WHISPER_MODEL = "tiny"
   ```
   *(Or use `LLM_PROVIDER = "gemini"` with `GEMINI_API_KEY = "..."`. Add `SARVAM_API_KEY = "..."` only if using `hinglish` mode.)*
4. Click **Deploy**.
