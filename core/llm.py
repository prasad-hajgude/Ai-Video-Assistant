import os
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mistralai import ChatMistralAI


PROVIDER_CONFIG = {
    "groq": {
        "env_keys": ("GROQ_API_KEY",),
        "default_model": "llama-3.3-70b-versatile",
        "model_env": "GROQ_MODEL",
    },
    "gemini": {
        "env_keys": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        "default_model": "gemini-2.5-flash",
        "model_env": "GEMINI_MODEL",
    },
    "mistral": {
        "env_keys": ("MISTRAL_API_KEY",),
        "default_model": "mistral-small-latest",
        "model_env": "MISTRAL_MODEL",
    },
}


def _get_key_for(provider: str) -> str:
    for env_name in PROVIDER_CONFIG[provider]["env_keys"]:
        val = os.getenv(env_name, "").strip()
        if val:
            return val
    return ""


def get_active_provider() -> str:
    """Resolve the LLM provider from LLM_PROVIDER env var or available API keys."""
    explicit = os.getenv("LLM_PROVIDER", "").strip().lower()
    if explicit in PROVIDER_CONFIG:
        return explicit
    for candidate in ("groq", "gemini", "mistral"):
        if _get_key_for(candidate):
            return candidate
    return "groq"


def has_llm_key(provider: str | None = None) -> bool:
    target = provider or get_active_provider()
    return bool(_get_key_for(target))


def get_llm(temperature: float = 0.3):
    """Instantiate the configured chat LLM (Groq, Google Gemini, or Mistral)."""
    provider = get_active_provider()
    api_key = _get_key_for(provider)
    cfg = PROVIDER_CONFIG[provider]
    model_name = os.getenv(cfg["model_env"], cfg["default_model"]).strip() or cfg["default_model"]

    if not api_key:
        expected = " or ".join(cfg["env_keys"])
        raise RuntimeError(f"{expected} is not set for provider '{provider}'.")

    if provider == "groq":
        return ChatGroq(model_name=model_name, groq_api_key=api_key, temperature=temperature)
    if provider == "gemini":
        return ChatGoogleGenerativeAI(model=model_name, google_api_key=api_key, temperature=temperature)
    return ChatMistralAI(model=model_name, mistral_api_key=api_key, temperature=temperature)
