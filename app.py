import html
import os
import re
import time
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# Sync Streamlit Cloud secrets to environment variables before importing core modules
try:
    for secret_key, secret_val in st.secrets.items():
        if isinstance(secret_val, str) and secret_key not in os.environ:
            os.environ[secret_key] = secret_val
except Exception:
    pass

from utils.audio_processor import process_input, fetch_youtube_captions, cleanup_files, is_youtube_url, DOWNLOAD_DIR
from core.llm import get_active_provider, has_llm_key
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain, ask_question

# ─── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Video Assistant",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@300;400;500&display=swap');

/* ── Root Variables ── */
:root {
    --bg: #0a0a0f;
    --surface: #111118;
    --surface-2: #1a1a25;
    --border: #2a2a3a;
    --accent: #7c3aed;
    --accent-glow: #9f67ff;
    --accent-2: #06b6d4;
    --text: #e8e8f0;
    --text-muted: #7070a0;
    --success: #10b981;
    --warning: #f59e0b;
    --danger: #ef4444;
}

/* ── Global Reset ── */
html, body, [class*="css"] {
    font-family: 'JetBrains Mono', monospace;
    background-color: var(--bg) !important;
    color: var(--text) !important;
}

.stApp {
    background: var(--bg) !important;
}

/* Animated grid background */
.stApp::before {
    content: '';
    position: fixed;
    top: 0; left: 0;
    width: 100%; height: 100%;
    background-image:
        linear-gradient(rgba(124, 58, 237, 0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(124, 58, 237, 0.03) 1px, transparent 1px);
    background-size: 40px 40px;
    pointer-events: none;
    z-index: 0;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}

[data-testid="stSidebar"] * {
    color: var(--text) !important;
}

/* ── Headings ── */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Syne', sans-serif !important;
    color: var(--text) !important;
}

/* ── Hero Title ── */
.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: clamp(2rem, 5vw, 3.5rem);
    font-weight: 800;
    line-height: 1.1;
    margin: 0;
    background: linear-gradient(135deg, #ffffff 0%, var(--accent-glow) 50%, var(--accent-2) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

.hero-sub {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    color: var(--text-muted);
    letter-spacing: 0.2em;
    text-transform: uppercase;
    margin-top: 0.5rem;
}

/* ── Cards ── */
.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    position: relative;
    overflow: hidden;
    transition: border-color 0.2s;
}

.card:hover {
    border-color: var(--accent);
}

.card::before {
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 3px; height: 100%;
    background: linear-gradient(180deg, var(--accent), var(--accent-2));
}

.card-title {
    font-family: 'Syne', sans-serif;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: var(--text-muted);
    margin-bottom: 0.75rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

.card-content {
    font-size: 0.875rem;
    line-height: 1.7;
    color: var(--text);
}

/* ── Accent Badge ── */
.badge {
    display: inline-block;
    padding: 0.2rem 0.6rem;
    border-radius: 4px;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
}

.badge-purple { background: rgba(124,58,237,0.2); color: var(--accent-glow); border: 1px solid rgba(124,58,237,0.3); }
.badge-cyan   { background: rgba(6,182,212,0.15); color: var(--accent-2);    border: 1px solid rgba(6,182,212,0.3); }
.badge-green  { background: rgba(16,185,129,0.15); color: var(--success);    border: 1px solid rgba(16,185,129,0.3); }

/* ── Input & Buttons ── */
.stTextInput > div > div > input,
.stSelectbox > div > div {
    background: var(--surface-2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
}

.stTextInput > div > div > input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(124,58,237,0.2) !important;
}

.stButton > button {
    background: linear-gradient(135deg, var(--accent), #5b21b6) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.875rem !important;
    letter-spacing: 0.05em !important;
    padding: 0.6rem 1.5rem !important;
    transition: all 0.2s !important;
    text-transform: uppercase !important;
}

.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 25px rgba(124,58,237,0.4) !important;
}

/* Secondary button */
.stButton > button[kind="secondary"] {
    background: var(--surface-2) !important;
    border: 1px solid var(--border) !important;
}

/* ── Progress / Status ── */
.status-bar {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.75rem 1rem;
    background: var(--surface-2);
    border-radius: 8px;
    margin: 0.4rem 0;
    border: 1px solid var(--border);
    font-size: 0.8rem;
}

.status-dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}

.dot-active   { background: var(--accent-glow); box-shadow: 0 0 8px var(--accent-glow); animation: pulse 1.5s infinite; }
.dot-done     { background: var(--success); }
.dot-pending  { background: var(--border); }

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50%       { opacity: 0.4; }
}

/* ── Chat ── */
.chat-container {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.25rem;
    max-height: 420px;
    overflow-y: auto;
    margin-bottom: 1rem;
}

.chat-msg {
    margin-bottom: 1rem;
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
}

.chat-label {
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    text-transform: uppercase;
}

.chat-bubble {
    display: inline-block;
    padding: 0.6rem 1rem;
    border-radius: 10px;
    font-size: 0.85rem;
    line-height: 1.6;
    max-width: 90%;
}

.user-label  { color: var(--accent-glow); }
.bot-label   { color: var(--accent-2); }

.user-bubble { background: rgba(124,58,237,0.15); border: 1px solid rgba(124,58,237,0.25); align-self: flex-end; }
.bot-bubble  { background: rgba(6,182,212,0.1);  border: 1px solid rgba(6,182,212,0.2);   align-self: flex-start; }

/* ── Divider ── */
hr {
    border: none !important;
    border-top: 1px solid var(--border) !important;
    margin: 1.5rem 0 !important;
}

/* ── Transcript box ── */
.transcript-box {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1.25rem;
    font-size: 0.82rem;
    line-height: 1.8;
    max-height: 300px;
    overflow-y: auto;
    color: var(--text-muted);
    white-space: pre-wrap;
    word-break: break-word;
}

/* ── Stale Streamlit elements ── */
.stProgress > div > div > div { background: var(--accent) !important; }
.stSpinner > div { border-top-color: var(--accent) !important; }
[data-testid="stMarkdownContainer"] p { color: var(--text) !important; }
label { color: var(--text-muted) !important; font-size: 0.8rem !important; }

/* scrollbar */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }
</style>
""", unsafe_allow_html=True)

# ─── Session State Init ──────────────────────────────────────────────────────────
for key, default in {
    "result": None,
    "chat_history": [],
    "processing": False,
    "pipeline_done": False,
    "pipeline_steps": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ─── Helpers ────────────────────────────────────────────────────────────────────
def step_status(steps: dict, key: str) -> str:
    s = steps.get(key, "pending")
    if s == "active":  return "dot-active"
    if s == "done":    return "dot-done"
    return "dot-pending"

def render_step_bar(label: str, key: str, icon: str):
    css = step_status(st.session_state.pipeline_steps, key)
    st.markdown(f"""
    <div class="status-bar">
        <div class="status-dot {css}"></div>
        <span>{icon} {label}</span>
    </div>""", unsafe_allow_html=True)

def format_card_html(text: str) -> str:
    """Escape raw HTML and preserve bold formatting and line breaks inside styled cards."""
    escaped = html.escape(text or "")
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    return escaped.replace("\n", "<br>")

# ─── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="hero-title" style="font-size:1.6rem">🎬 AI<br>Video</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Meeting Intelligence</div>', unsafe_allow_html=True)
    st.markdown("---")

    st.markdown('<span class="badge badge-purple">Input</span>', unsafe_allow_html=True)
    input_mode = st.radio(
        "Source Type",
        ["🔗 URL (YouTube / Media)", "📁 Upload Audio / Video", "📝 Paste Transcript"],
        label_visibility="collapsed",
    )

    source = ""
    uploaded_file = None
    pasted_transcript = ""

    if input_mode == "🔗 URL (YouTube / Media)":
        source = st.text_input(
            "YouTube, Video, or Direct Audio URL",
            placeholder="https://youtube.com/watch?v=... or https://.../audio.mp3",
        )
        st.caption("Tip: YouTube often blocks cloud server IPs. If a YouTube URL is blocked on Streamlit Cloud, use Upload or Paste Transcript.")
    elif input_mode == "📁 Upload Audio / Video":
        uploaded_file = st.file_uploader(
            "Upload Audio / Video",
            type=["mp4", "mp3", "wav", "m4a", "mov", "mkv", "webm", "ogg"],
            help="Works reliably on both local PC and Streamlit Cloud.",
        )
    else:
        pasted_transcript = st.text_area(
            "Paste Transcript or Meeting Notes",
            height=150,
            placeholder="Paste video captions or meeting notes here for instant AI insights & RAG chat...",
        )

    language = st.selectbox("Language", ["english", "hinglish"], index=0)

    provider_labels = {
        "groq": "Groq (Free - GPT-OSS 120B)",
        "gemini": "Google Gemini (Free - 3.5 Flash Lite)",
        "mistral": "Mistral AI",
    }
    provider_keys = list(provider_labels.keys())
    default_provider = get_active_provider()
    if default_provider not in provider_keys:
        default_provider = "groq"

    with st.expander("⚙️ Settings & API Keys", expanded=not has_llm_key(default_provider)):
        selected_provider = st.selectbox(
            "LLM Provider",
            provider_keys,
            index=provider_keys.index(default_provider),
            format_func=lambda k: provider_labels[k],
            help="Groq and Google Gemini offer free API keys with no credit card required.",
        )

        if selected_provider == "groq":
            llm_key_input = st.text_input(
                "Groq API Key (Free at console.groq.com/keys)",
                value=os.getenv("GROQ_API_KEY", ""),
                type="password",
                help="Create a free key at https://console.groq.com/keys",
            )
        elif selected_provider == "gemini":
            llm_key_input = st.text_input(
                "Gemini API Key (Free at aistudio.google.com/apikey)",
                value=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY", ""),
                type="password",
                help="Create a free key at https://aistudio.google.com/apikey",
            )
        else:
            llm_key_input = st.text_input(
                "Mistral API Key",
                value=os.getenv("MISTRAL_API_KEY", ""),
                type="password",
                help="Requires an active plan at https://console.mistral.ai",
            )

        sarvam_input = st.text_input(
            "Sarvam API Key (Hinglish only)",
            value=os.getenv("SARVAM_API_KEY", ""),
            type="password",
            help="Required only when Language is set to hinglish",
        )
        whisper_options = ["tiny", "base", "small"]
        current_whisper = os.getenv("WHISPER_MODEL", "small")
        if current_whisper not in whisper_options:
            current_whisper = "small"
        whisper_choice = st.selectbox(
            "Whisper Model (English)",
            whisper_options,
            index=whisper_options.index(current_whisper),
            help="Use 'tiny' or 'base' on Streamlit Community Cloud to stay within RAM limits.",
        )

    run_btn = st.button("⚡  Analyse", use_container_width=True)

    if st.session_state.pipeline_done:
        st.markdown("---")
        st.markdown('<span class="badge badge-green">Pipeline Status</span>', unsafe_allow_html=True)
        for step, icon, label in [
            ("audio",      "🔊", "Audio Processing"),
            ("transcript", "📝", "Transcription"),
            ("title",      "🏷️", "Title Generation"),
            ("summary",    "📋", "Summarisation"),
            ("extract",    "🔍", "Extraction"),
            ("rag",        "🧠", "RAG Engine"),
        ]:
            render_step_bar(label, step, icon)

# ─── Main Area ──────────────────────────────────────────────────────────────────
st.markdown('<div class="hero-title">AI Video Assistant</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">Transcribe · Summarise · Chat with your meetings</div>', unsafe_allow_html=True)
st.markdown("---")

# ── Run Pipeline ────────────────────────────────────────────────────────────────
if run_btn:
    os.environ["LLM_PROVIDER"] = selected_provider
    if llm_key_input.strip():
        key_env_map = {
            "groq": "GROQ_API_KEY",
            "gemini": "GEMINI_API_KEY",
            "mistral": "MISTRAL_API_KEY",
        }
        os.environ[key_env_map[selected_provider]] = llm_key_input.strip()
    if sarvam_input.strip():
        os.environ["SARVAM_API_KEY"] = sarvam_input.strip()
    os.environ["WHISPER_MODEL"] = whisper_choice

    resolved_source = source.strip()
    uploaded_temp_path = None
    if input_mode == "📁 Upload Audio / Video" and uploaded_file is not None:
        os.makedirs(DOWNLOAD_DIR, exist_ok=True)
        safe_name = os.path.basename(uploaded_file.name)
        uploaded_temp_path = os.path.join(DOWNLOAD_DIR, safe_name)
        with open(uploaded_temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        resolved_source = uploaded_temp_path

    missing_input = (
        (input_mode == "🔗 URL (YouTube / Media)" and not resolved_source)
        or (input_mode == "📁 Upload Audio / Video" and not resolved_source)
        or (input_mode == "📝 Paste Transcript" and not pasted_transcript.strip())
    )

    if missing_input:
        st.error("Please provide a URL, upload an audio/video file, or paste a transcript in the sidebar.")
    elif not has_llm_key(selected_provider):
        st.error(
            f"API key is missing for {provider_labels[selected_provider]}. "
            "Add it in Settings & API Keys in the sidebar (Groq and Gemini keys are free with no card required) or in Streamlit Secrets."
        )
    elif input_mode != "📝 Paste Transcript" and language == "hinglish" and not os.getenv("SARVAM_API_KEY"):
        st.error("SARVAM_API_KEY is missing for Hinglish mode. Add it in `.env`, Streamlit Secrets, or Settings & API Keys in the sidebar.")
    else:
        st.session_state.pipeline_done = False
        st.session_state.result = None
        st.session_state.chat_history = []
        st.session_state.pipeline_steps = {}

        def update_step(key, state):
            st.session_state.pipeline_steps[key] = state

        chunks = []
        try:
            with st.status("⚙️ Analysing your content...", expanded=True) as status_box:
                transcript = None
                source_note = None

                if input_mode == "📝 Paste Transcript":
                    st.write("📝 Using pasted transcript...")
                    update_step("audio", "done")
                    update_step("transcript", "done")
                    transcript = pasted_transcript.strip()
                else:
                    update_step("audio", "active")
                    st.write("🔊 Acquiring & processing audio...")
                    try:
                        chunks = process_input(resolved_source)
                        update_step("audio", "done")

                        update_step("transcript", "active")
                        st.write(f"📝 Transcribing ({language})...")
                        transcript = transcribe_all(chunks, language)
                        update_step("transcript", "done")
                    except Exception as audio_err:
                        if resolved_source.startswith(("http://", "https://")) and is_youtube_url(resolved_source):
                            st.write("⚠️ Direct audio download blocked — trying YouTube captions...")
                            try:
                                transcript = fetch_youtube_captions(resolved_source, language=language)
                                update_step("audio", "done")
                                update_step("transcript", "done")
                                source_note = "YouTube blocked direct audio download on this server, so video captions were used instead."
                            except Exception as cap_err:
                                raise RuntimeError(
                                    f"YouTube blocked requests from this cloud server IP ({cap_err}). "
                                    "Switch to '📁 Upload Audio / Video' or '📝 Paste Transcript' in the sidebar, or run locally on your PC."
                                ) from audio_err
                        else:
                            raise
                    finally:
                        cleanup_files(chunks)
                        if uploaded_temp_path:
                            cleanup_files([uploaded_temp_path])

                if not transcript or not transcript.strip():
                    raise RuntimeError("No speech or captions were detected in the provided input.")

                update_step("title", "active")
                st.write("🏷️ Generating title...")
                title = generate_title(transcript)
                update_step("title", "done")

                update_step("summary", "active")
                st.write("📋 Summarising transcript...")
                summary = summarize(transcript)
                update_step("summary", "done")

                update_step("extract", "active")
                st.write("🔍 Extracting action items, decisions & questions...")
                action_items  = extract_action_items(transcript)
                decisions     = extract_key_decisions(transcript)
                questions     = extract_questions(transcript)
                update_step("extract", "done")

                update_step("rag", "active")
                st.write("🧠 Indexing transcript for RAG chat...")
                rag_chain = build_rag_chain(transcript)
                update_step("rag", "done")

                status_box.update(label="✅ Analysis complete!", state="complete", expanded=False)

            st.session_state.result = {
                "title": title,
                "transcript": transcript,
                "summary": summary,
                "action_items": action_items,
                "key_decisions": decisions,
                "open_questions": questions,
                "rag_chain": rag_chain,
                "source_note": source_note,
                "provider": provider_labels[selected_provider],
            }
            st.session_state.pipeline_done = True
            time.sleep(0.3)
            st.rerun()

        except Exception as e:
            for k in ["audio","transcript","title","summary","extract","rag"]:
                if st.session_state.pipeline_steps.get(k) == "active":
                    st.session_state.pipeline_steps[k] = "pending"
            err_str = str(e)
            if "402" in err_str or "billing_no_api_budget_configured" in err_str:
                st.error(
                    "❌ Mistral API returned 402 (no active plan/budget). "
                    "Switch LLM Provider in the sidebar to 'Groq (Free)' or 'Google Gemini (Free)'."
                )
            else:
                st.error(f"❌ {e}")

# ── Results ──────────────────────────────────────────────────────────────────────
if st.session_state.result:
    r = st.session_state.result

    if r.get("source_note"):
        st.info(f"ℹ️ {r['source_note']}")

    # Title + Quick Actions Bar
    words = len(r["transcript"].split())
    read_mins = max(1, round(words / 200))

    st.markdown(f"""
    <div class="card">
        <div class="card-title">📌 Session Title</div>
        <div style="font-family:'Syne',sans-serif;font-size:1.4rem;font-weight:700;color:var(--text)">
            {format_card_html(r['title'])}
        </div>
    </div>""", unsafe_allow_html=True)

    m1, m2, m3, dl1, dl2, clr = st.columns([1, 1, 1.5, 1.3, 1.3, 1])
    m1.metric("Words", f"{words:,}")
    m2.metric("Read Time", f"~{read_mins} min")
    m3.metric("Model", r.get("provider", "AI").split(" (")[0])

    summary_md = (
        f"# {r['title']}\n\n"
        f"## Summary\n{r['summary']}\n\n"
        f"## Action Items\n{r['action_items']}\n\n"
        f"## Key Decisions\n{r['key_decisions']}\n\n"
        f"## Open Questions\n{r['open_questions']}\n"
    )
    dl1.download_button("⬇️ Summary.md", data=summary_md, file_name="summary.md", mime="text/markdown", use_container_width=True)
    dl2.download_button("⬇️ Transcript.txt", data=r["transcript"], file_name="transcript.txt", mime="text/plain", use_container_width=True)
    if clr.button("🔄 Reset", type="secondary", use_container_width=True):
        st.session_state.result = None
        st.session_state.chat_history = []
        st.session_state.pipeline_done = False
        st.session_state.pipeline_steps = {}
        st.rerun()

    tab_insights, tab_transcript, tab_chat = st.tabs(["📋 Insights", "📝 Full Transcript", "💬 Chat with Video"])

    with tab_insights:
        st.markdown(f"""
        <div class="card">
            <div class="card-title">📋 Summary</div>
            <div class="card-content">{format_card_html(r['summary'])}</div>
        </div>""", unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3, gap="medium")
        with c1:
            st.markdown(f"""
            <div class="card">
                <div class="card-title">✅ Action Items</div>
                <div class="card-content">{format_card_html(r['action_items'])}</div>
            </div>""", unsafe_allow_html=True)
        with c2:
            st.markdown(f"""
            <div class="card">
                <div class="card-title">🔑 Key Decisions</div>
                <div class="card-content">{format_card_html(r['key_decisions'])}</div>
            </div>""", unsafe_allow_html=True)
        with c3:
            st.markdown(f"""
            <div class="card">
                <div class="card-title">❓ Open Questions</div>
                <div class="card-content">{format_card_html(r['open_questions'])}</div>
            </div>""", unsafe_allow_html=True)

    with tab_transcript:
        search_term = st.text_input("🔍 Search transcript", placeholder="Type a keyword to filter...")
        display_text = r["transcript"]
        if search_term.strip():
            sentences = re.split(r"(?<=[.!?])\s+", display_text)
            matched = [s for s in sentences if search_term.strip().lower() in s.lower()]
            display_text = "\n\n".join(matched) if matched else f"No matches found for '{search_term.strip()}'."
        st.markdown(f'<div class="transcript-box">{html.escape(display_text)}</div>', unsafe_allow_html=True)

    with tab_chat:
        st.caption("Click a quick prompt or ask your own question below:")
        q_cols = st.columns(4, gap="small")
        quick_prompts = [
            "What are the main takeaways?",
            "List all action items and owners",
            "What decisions were finalized?",
            "What questions are unresolved?",
        ]
        selected_quick = None
        for idx, qp in enumerate(quick_prompts):
            if q_cols[idx].button(qp, key=f"qp_{idx}", use_container_width=True):
                selected_quick = qp

        for msg in st.session_state.chat_history:
            with st.chat_message("user" if msg["role"] == "user" else "assistant"):
                st.markdown(msg["content"])

        typed_q = st.chat_input("Ask anything about this video or meeting...")
        active_query = selected_quick or (typed_q.strip() if typed_q else None)

        if active_query:
            with st.chat_message("user"):
                st.markdown(active_query)
            with st.chat_message("assistant"):
                with st.spinner("Thinking…"):
                    answer = ask_question(r["rag_chain"], active_query)
                st.markdown(answer)
            st.session_state.chat_history.append({"role": "user", "content": active_query})
            st.session_state.chat_history.append({"role": "assistant", "content": answer})
            st.rerun()

        if st.session_state.chat_history:
            if st.button("🗑️ Clear Chat", type="secondary"):
                st.session_state.chat_history = []
                st.rerun()

else:
    # Empty state
    st.markdown("""
    <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;padding:4rem 2rem;text-align:center">
        <div style="font-size:4rem;margin-bottom:1rem">🎬</div>
        <div style="font-family:'Syne',sans-serif;font-size:1.5rem;font-weight:700;color:var(--text);margin-bottom:0.5rem">
            Ready to Analyse
        </div>
        <div style="color:var(--text-muted);font-size:0.85rem;max-width:440px;line-height:1.7">
            Choose <strong>URL</strong>, <strong>Upload Audio / Video</strong>, or <strong>Paste Transcript</strong> in the sidebar and click <strong>Analyse</strong>.
        </div>
        <div style="margin-top:2rem;display:flex;gap:1rem;flex-wrap:wrap;justify-content:center">
            <span class="badge badge-purple">Transcription</span>
            <span class="badge badge-cyan">Summarisation</span>
            <span class="badge badge-green">RAG Chat</span>
        </div>
    </div>""", unsafe_allow_html=True)
