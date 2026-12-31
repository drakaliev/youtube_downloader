import argparse
import shutil
import tempfile
from pathlib import Path
from typing import Callable

import imageio_ffmpeg
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError


def get_ffmpeg_path() -> str:
    return shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()


def download(
    url: str,
    output_dir: Path,
    progress_callback: Callable[[dict], None] | None = None,
    cookies_from_browser: str | None = None,
    cookies_text: str | None = None,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    options = {
        "format": "bv*+ba/b",
        "ffmpeg_location": get_ffmpeg_path(),
        "merge_output_format": "mp4",
        "outtmpl": str(output_dir / "%(title)s [%(id)s].%(ext)s"),
        "noplaylist": True,
        "restrictfilenames": False,
        "writethumbnail": False,
        "addmetadata": True,
        "impersonate": "chrome",
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "web"],
            }
        },
        "postprocessors": [
            {
                "key": "FFmpegMetadata",
            }
        ],
        "progress_hooks": [progress_callback] if progress_callback else [],
    }
    if cookies_from_browser:
        options["cookiesfrombrowser"] = (cookies_from_browser,)

    cookie_file: Path | None = None
    try:
        if cookies_text:
            cookie_file = Path(tempfile.mkstemp(prefix="ytcookies_", suffix=".txt")[1])
            cookie_file.write_text(cookies_text, encoding="utf-8")
            options["cookiefile"] = str(cookie_file)

        with YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            if info is None:
                raise DownloadError("Unable to retrieve video information.")

            if "requested_downloads" in info:
                for requested in info["requested_downloads"]:
                    filepath = requested.get("filepath")
                    if filepath:
                        return Path(filepath)

            return Path(ydl.prepare_filename(info)).resolve()
    finally:
        if cookie_file is not None:
            cookie_file.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download a YouTube video at the highest available quality."
    )
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(tempfile.gettempdir()) / "youtube_downloads",
        help="Download folder",
    )
    args = parser.parse_args()

    try:
        download(args.url, args.output)
    except RuntimeError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
