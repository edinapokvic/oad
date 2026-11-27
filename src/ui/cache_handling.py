from pathlib import Path

from src.utils.config import STATIC_DIR

def static_url(path: str) -> str:
    """Return <path>?v=<modification_time> so changed files get a fresh URL and get reloaded"""
    print(STATIC_DIR + path)
    file_path = Path(STATIC_DIR + path)
    try:
        version = int(file_path.stat().st_mtime)
    except FileNotFoundError:
        print(file_path)
        version = 0
    return f"/static/{path}?v={version}"

def init_cache_handling(templates):
  templates.env.globals["static_url"] = static_url