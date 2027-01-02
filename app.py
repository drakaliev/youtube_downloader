import runpy
import sys
from pathlib import Path

APP_DIRECTORY = Path(__file__).resolve().parent / "youtube_downloader_2"
sys.path.insert(0, str(APP_DIRECTORY))
try:
    runpy.run_path(
        str(APP_DIRECTORY / "streamlit_app.py"),
        run_name="__main__",
    )
finally:
    sys.path.remove(str(APP_DIRECTORY))
