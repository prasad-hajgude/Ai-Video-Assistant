import os
import re
import uuid
from urllib.parse import parse_qs, urlparse
import requests
import yt_dlp
from pydub import AudioSegment

DOWNLOAD_DIR = "downloades"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

DIRECT_MEDIA_EXTS = (".mp3", ".wav", ".m4a", ".mp4", ".mov", ".mkv", ".webm", ".ogg", ".flac", ".aac")


def is_youtube_url(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return "youtube.com" in host or host in ("youtu.be", "www.youtu.be")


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
    """Fetch YouTube captions via youtube-transcript-api when audio download is blocked."""
    from youtube_transcript_api import YouTubeTranscriptApi

    video_id = extract_youtube_video_id(url)
    if not video_id:
        raise ValueError("Could not extract a valid YouTube video ID from the URL.")

    preferred_langs = ["en", "en-US", "en-GB", "en-IN", "hi"]
    api = YouTubeTranscriptApi()

    try:
        try:
            fetched = api.fetch(video_id, languages=preferred_langs)
        except Exception as first_err:
            err_name = type(first_err).__name__
            if "IpBlocked" in err_name or "RequestBlocked" in err_name or "blocking requests from your IP" in str(first_err):
                raise RuntimeError("YouTube blocked transcript requests from this cloud server IP.") from first_err
            transcript_list = api.list(video_id)
            chosen = next(iter(transcript_list), None)
            if chosen is None:
                raise RuntimeError("No captions are available for this YouTube video.")
            if language.lower() == "hinglish" and getattr(chosen, "is_translatable", False):
                try:
                    chosen = chosen.translate("en")
                except Exception:
                    pass
            fetched = chosen.fetch()
    except RuntimeError:
        raise
    except Exception as exc:
        msg = str(exc)
        if "IpBlocked" in type(exc).__name__ or "RequestBlocked" in type(exc).__name__ or "blocking requests from your IP" in msg:
            raise RuntimeError("YouTube blocked transcript requests from this cloud server IP.") from exc
        raise RuntimeError(f"Could not fetch captions: {msg.splitlines()[0]}") from exc

    parts = [getattr(item, "text", None) or item["text"] for item in fetched]
    text = " ".join(p.strip() for p in parts if p and p.strip())
    if not text:
        raise RuntimeError("Fetched YouTube captions were empty.")
    return text


def _download_direct_media_url(url: str) -> str | None:
    """Download a direct audio/video file URL (e.g., .mp3, .mp4, .wav) and convert to WAV."""
    path = urlparse(url).path.lower()
    ext = os.path.splitext(path)[1]
    is_direct_ext = ext in DIRECT_MEDIA_EXTS

    if not is_direct_ext:
        try:
            head = requests.head(url, allow_redirects=True, timeout=10)
            ctype = (head.headers.get("Content-Type") or "").lower()
            if not (ctype.startswith("audio/") or ctype.startswith("video/")):
                return None
            ext = "." + ctype.split("/")[-1].split(";")[0].strip()
        except Exception:
            return None

    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    raw_path = os.path.join(DOWNLOAD_DIR, f"direct_{uuid.uuid4().hex[:8]}{ext or '.mp4'}")
    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with open(raw_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
    try:
        return convert_to_wav(raw_path)
    finally:
        if os.path.exists(raw_path):
            os.remove(raw_path)


def download_youtube_audio(url: str) -> str:
    """Download audio from YouTube, other video platforms via yt-dlp, or direct media URLs."""
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    if not is_youtube_url(url):
        direct_wav = _download_direct_media_url(url)
        if direct_wav:
            return direct_wav

    output_path = os.path.join(DOWNLOAD_DIR, f"%(id)s_{uuid.uuid4().hex[:6]}.%(ext)s")
    if is_youtube_url(url):
        client_attempts = [["android_vr"], ["tv"], ["ios"], ["web"]]
    else:
        client_attempts = [None]

    last_error = None
    for clients in client_attempts:
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": output_path,
            "noplaylist": True,
            "retries": 3,
            "fragment_retries": 3,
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
        if clients:
            ydl_opts["extractor_args"] = {"youtube": {"player_client": clients}}
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = os.path.splitext(ydl.prepare_filename(info))[0] + ".wav"
            if os.path.exists(filename):
                return filename
        except Exception as exc:
            last_error = exc

    err_msg = str(last_error or "Unknown error").splitlines()[0]
    if "Sign in to confirm" in str(last_error) or "403" in str(last_error):
        raise RuntimeError("YouTube blocked audio download from this server IP (bot check / HTTP 403).")
    raise RuntimeError(f"Media download failed: {err_msg}")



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

def cleanup_files(paths: list[str]) -> None:
    """Remove temporary audio/chunk files after processing."""
    for p in paths:
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except OSError:
            pass


def process_input(source: str) -> list:
    if source.startswith("http://") or source.startswith("https://"):
        print("Detected URL. Downloading audio...")
        wav_path = download_youtube_audio(source)
    else:
        print("Detected local file. Converting to WAV...")
        wav_path = convert_to_wav(source)

    print("Chunking audio...")
    chunks = chunk_audio(wav_path)
    print(f"Audio ready — {len(chunks)} chunk(s) created.")
    return chunks


