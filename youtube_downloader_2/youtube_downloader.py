import os
import shutil
import tempfile
from pathlib import Path, PureWindowsPath
from typing import Any, Callable
from urllib.parse import urlsplit

import imageio_ffmpeg
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

VIDEO_EXTENSIONS = frozenset(
    {".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v"}
)


def is_youtube_url(url: str) -> bool:
    try:
        parsed = urlsplit(url.strip())
    except ValueError:
        return False

    host = (parsed.hostname or "").lower()
    return (
        parsed.scheme in {"http", "https"}
        and (host == "youtu.be" or host == "youtube.com" or host.endswith(".youtube.com"))
        and bool(parsed.path.strip("/"))
    )


def list_videos(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []

    videos = (
        video
        for video in folder.iterdir()
        if video.is_file() and video.suffix.lower() in VIDEO_EXTENSIONS
    )
    return sorted(videos, key=lambda video: video.stat().st_mtime, reverse=True)


def clear_downloads(folder: Path) -> int:
    videos = list_videos(folder)
    for video in videos:
        video.unlink()
    return len(videos)


def validate_cookie_text(cookie_text: str) -> None:
    lines = cookie_text.splitlines()
    if not any(
        line.strip() in {"# Netscape HTTP Cookie File", "# HTTP Cookie File"}
        for line in lines
    ):
        raise ValueError("Upload a Netscape-format YouTube cookies.txt file.")

    for line in lines:
        if line.startswith("#HttpOnly_"):
            fields = line[len("#HttpOnly_") :].split("\t")
        elif line.startswith("#"):
            continue
        else:
            fields = line.split("\t")

        if len(fields) < 7:
            continue

        domain = fields[0].lstrip(".").lower()
        if (
            domain == "youtube.com"
            or domain.endswith(".youtube.com")
            or domain == "youtu.be"
            or domain.endswith(".youtu.be")
        ):
            return

    raise ValueError("The cookies.txt file does not contain YouTube cookies.")


def resolve_download_directory(directory: str | Path) -> Path:
    if isinstance(directory, str):
        directory = directory.strip()
        if not directory:
            raise ValueError("Choose a local folder for the downloaded video.")
        directory = os.path.expandvars(directory)

    return Path(directory).expanduser().resolve()


def is_windows_absolute_path(directory: str) -> bool:
    return PureWindowsPath(directory.strip()).is_absolute()


def download_video(
    url: str,
    output_dir: str | Path,
    progress_callback: Callable[[dict[str, Any]], None] | None = None,
    cookies_text: str | None = None,
) -> Path:
    url = url.strip()
    if not is_youtube_url(url):
        raise ValueError("Enter a valid YouTube video URL.")
    if cookies_text is not None:
        validate_cookie_text(cookies_text)

    output_dir = resolve_download_directory(output_dir)
    if output_dir.exists() and not output_dir.is_dir():
        raise NotADirectoryError(
            f"The download folder path exists but is not a folder: {output_dir}"
        )
    output_dir.mkdir(parents=True, exist_ok=True)
    options: dict[str, Any] = {
        "format": "bv*+ba/b",
        "ffmpeg_location": shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe(),
        "merge_output_format": "mp4",
        "outtmpl": str(output_dir / "%(title).180B [%(id)s].%(ext)s"),
        "noplaylist": True,
        "restrictfilenames": False,
        "writethumbnail": False,
        "addmetadata": True,
        "postprocessors": [{"key": "FFmpegMetadata"}],
        "progress_hooks": [progress_callback] if progress_callback else [],
    }

    cookie_file_path: Path | None = None
    try:
        if cookies_text is None:
            options["cookiesfrombrowser"] = ("chrome",)
        else:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                prefix="ytcookies_",
                suffix=".txt",
                delete=False,
            ) as cookie_file:
                cookie_file_path = Path(cookie_file.name)
                cookie_file.write(cookies_text)
            options["cookiefile"] = str(cookie_file_path)

        with YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            if info is None:
                raise DownloadError("Unable to retrieve video information.")

            for requested in info.get("requested_downloads", []):
                filepath = requested.get("filepath")
                if filepath:
                    return Path(filepath).resolve()

            return Path(ydl.prepare_filename(info)).resolve()
    finally:
        if cookie_file_path is not None:
            cookie_file_path.unlink(missing_ok=True)
