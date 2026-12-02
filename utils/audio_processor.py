import os
import re
from urllib.parse import parse_qs, urlparse
import yt_dlp
from pydub import AudioSegment

DOWNLOAD_DIR = 'downloades'
os.makedirs(DOWNLOAD_DIR,exist_ok = True)

def extract_youtube_video_id(url: str) -> str | None:
    """Extract the 11-character YouTube video ID from watch, share, embed, or shorts URLs."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host in ("youtu.be", "www.youtu.be"):
        vid = parsed.path.lstrip("/").split("/")[0]
        return vid or None
    if "youtube.com" in host:
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]
        for prefix in ("/shorts/", "/embed/", "/live/"):
            if parsed.path.startswith(prefix):
                return parsed.path[len(prefix):].split("/")[0] or None
    match = re.search(r"(?:v=|/)([0-9A-Za-z_-]{11})(?:[?&/]|$)", url)
    return match.group(1) if match else None


def fetch_youtube_captions(url: str, language: str = "english") -> str:
    """Fetch YouTube captions via youtube-transcript-api when audio download is blocked (e.g. HTTP 403)."""
    from youtube_transcript_api import YouTubeTranscriptApi

    video_id = extract_youtube_video_id(url)
    if not video_id:
        raise ValueError("Could not extract a valid YouTube video ID from the URL.")

    preferred_langs = ["en", "en-US", "en-GB", "en-IN", "hi"]
    api = YouTubeTranscriptApi()

    try:
        fetched = api.fetch(video_id, languages=preferred_langs)
    except Exception:
        transcript_list = api.list(video_id)
        chosen = next(iter(transcript_list), None)
        if chosen is None:
            raise RuntimeError("No captions available for this YouTube video.")
        if language.lower() == "hinglish" and getattr(chosen, "is_translatable", False):
            try:
                chosen = chosen.translate("en")
            except Exception:
                pass
        fetched = chosen.fetch()

    parts = [getattr(item, "text", None) or item["text"] for item in fetched]
    text = " ".join(p.strip() for p in parts if p and p.strip())
    if not text:
        raise RuntimeError("Fetched YouTube captions were empty.")
    return text


def download_youtube_audio(url :str) ->str:
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    output_path = os.path.join(DOWNLOAD_DIR, "%(id)s.%(ext)s")
    client_attempts = [
        ["android_vr"],
        ["tv"],
        ["ios"],
        ["web"],
    ]
    last_error = None

    for clients in client_attempts:
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": output_path,
            "noplaylist": True,
            "retries": 3,
            "fragment_retries": 3,
            "extractor_args": {"youtube": {"player_client": clients}},
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "wav",
                    "preferredquality": "192",
                }
            ],
            "quiet": True,
            "no_warnings": True,
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = os.path.splitext(ydl.prepare_filename(info))[0] + ".wav"
            if os.path.exists(filename):
                return filename
        except Exception as exc:
            last_error = exc

    raise RuntimeError(
        f"YouTube audio download failed ({last_error}). "
        "YouTube often blocks cloud server IPs (HTTP 403). "
        "Upload the audio/video file in the sidebar or run locally if needed."
    )



def convert_to_wav(input_path: str) -> str:
    """Convert any audio/video file to WAV format using pydub."""
    output_path = os.path.splitext(input_path)[0] + "_converted.wav"
    audio = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000) #16khz
    audio.export(output_path, format="wav")
    return output_path



def chunk_audio(wav_path : str , chunk_minutes : int = 10) -> list:
    audio = AudioSegment.from_wav(wav_path)
    chunk_ms = chunk_minutes * 60 * 1000 

    chunks = []

    for i, start in enumerate(range(0,len(audio),chunk_ms)):
        chunk = audio[start : start + chunk_ms]
        chunk_path = f"{wav_path}_chunk_{i}.wav"
        chunk.export(chunk_path , format = "wav")

        chunks.append(chunk_path)
    
    return chunks

def process_input(source: str) -> list:
    if source.startswith("http://") or source.startswith("https://"):
        print("Detected YouTube URL. Downloading audio...")
        wav_path = download_youtube_audio(source)
    else:
        print("Detected local file. Converting to WAV...")
        wav_path = convert_to_wav(source)

    print("Chunking audio...")
    chunks = chunk_audio(wav_path)
    print(f"Audio ready — {len(chunks)} chunk(s) created.")
    return chunks


