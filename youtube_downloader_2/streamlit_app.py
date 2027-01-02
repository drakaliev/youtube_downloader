import mimetypes
import os
from pathlib import Path
from typing import Any

import streamlit as st
from yt_dlp.utils import DownloadError

from youtube_downloader import (
    clear_downloads,
    download_video,
    is_windows_absolute_path,
    is_youtube_url,
    list_videos,
    resolve_download_directory,
    validate_cookie_text,
)

DEFAULT_DOWNLOAD_DIR = Path(__file__).resolve().parent / "downloads"

st.set_page_config(
    page_title="YouTube Downloader 2",
    page_icon=":material/download:",
    layout="wide",
)

st.html(
    """
    <style>
    .st-key-sunset_background {
        min-height: calc(100vh - 2rem);
        padding: clamp(1.25rem, 3vw, 2.5rem);
        border: 1px solid rgba(255, 210, 164, 0.28);
        border-radius: 1.25rem;
        background:
            repeating-linear-gradient(
                to bottom,
                transparent 0 24px,
                rgba(19, 12, 29, 0.12) 25px 29px
            ),
            radial-gradient(
                circle at 82% 5rem,
                rgba(255, 214, 145, 0.3) 0 3rem,
                rgba(255, 153, 123, 0.2) 3.1rem 5rem,
                transparent 5.2rem
            ),
            linear-gradient(
                160deg,
                #1c1830 0%,
                #392142 38%,
                #783d5a 68%,
                #2d1c3a 100%
            );
    }
    </style>
    """
)

with st.container(key="sunset_background"):
    st.title("YouTube video downloader")
    st.caption("Save a video, then preview it from your library.")
    st.caption(
        "The download folder is on the machine running Streamlit. When hosted, "
        "that means the server, not your computer."
    )
    st.link_button(
        "Open YouTube in Chrome to sign in",
        "https://www.youtube.com/",
        icon=":material/open_in_new:",
    )

    url = st.text_input(
        "YouTube URL",
        placeholder="https://www.youtube.com/watch?v=...",
        key="youtube_url",
    )
    output_text = st.text_input(
        "Download folder",
        value=str(DEFAULT_DOWNLOAD_DIR),
        help=(
            "This folder is on the machine running Streamlit. Hosted apps cannot "
            "write directly to your computer's drives."
        ),
        key="download_folder",
    )
    client_windows_path = (
        os.name != "nt" and is_windows_absolute_path(output_text)
    )
    if client_windows_path:
        st.info(
            "The hosted server cannot access your Windows drive. This download "
            "will be stored on the server; use the device download button to "
            "save it through your browser."
        )
    uploaded_cookie_file = st.file_uploader(
        "YouTube cookies.txt (optional)",
        type=["txt"],
        help="Upload a Netscape-format cookies.txt file containing YouTube cookies.",
        key="youtube_cookies",
    )
    with st.form("download_video"):
        submitted = st.form_submit_button(
            "Download video",
            type="primary",
        )

    st.caption(
        "Cookies grant access to your YouTube account. Do not upload them to a "
        "public app or one you do not control. The upload stays in this app "
        "session until removed or the session ends; a temporary server file is "
        "used for the download and deleted afterward."
    )

    def remove_uploaded_cookies() -> None:
        st.session_state["youtube_cookies"] = None

    st.button(
        "Remove uploaded cookies",
        key="remove_uploaded_cookies",
        on_click=remove_uploaded_cookies,
        disabled=uploaded_cookie_file is None,
    )

    cookie_text: str | None = None
    cookie_error: str | None = None
    if uploaded_cookie_file is not None:
        try:
            cookie_text = uploaded_cookie_file.getvalue().decode("utf-8-sig")
            validate_cookie_text(cookie_text)
        except UnicodeDecodeError:
            cookie_error = "The cookies.txt file must be UTF-8 text."
        except ValueError as error:
            cookie_error = str(error)

    if submitted:
        if cookie_error:
            st.error(cookie_error)
        elif not is_youtube_url(url):
            st.error("Enter a valid YouTube video URL.")
        elif not output_text.strip():
            st.error("Choose a folder for the downloaded video.")
        else:
            try:
                output_dir = (
                    DEFAULT_DOWNLOAD_DIR
                    if client_windows_path
                    else resolve_download_directory(output_text)
                )
            except (OSError, ValueError) as error:
                st.error(f"Invalid download folder: {error}")
            else:
                if output_dir.exists() and not output_dir.is_dir():
                    st.error(
                        f"The download folder path exists but is not a folder: {output_dir}"
                    )
                else:
                    progress = st.progress(0.0, text="Preparing download...")

                    def update_progress(info: dict[str, Any]) -> None:
                        if info.get("status") == "downloading":
                            downloaded = info.get("downloaded_bytes", 0)
                            total = info.get("total_bytes") or info.get("total_bytes_estimate")
                            if total:
                                fraction = min(downloaded / total, 1.0)
                                progress.progress(fraction, text="Downloading video...")
                        elif info.get("status") == "finished":
                            progress.progress(1.0, text="Processing video...")

                    try:
                        with st.spinner("Downloading from YouTube..."):
                            output_file = download_video(
                                url.strip(),
                                output_dir,
                                update_progress,
                                cookies_text=cookie_text,
                            )

                        if not output_file.is_file():
                            raise FileNotFoundError(
                                "Download finished without creating the expected file: "
                                f"{output_file}"
                            )

                        progress.progress(1.0, text="Download complete")
                        st.success(f"Saved video: {output_file.name}")
                    except DownloadError as error:
                        progress.empty()
                        error_text = str(error)
                        if "Sign in to confirm" in error_text or "not a bot" in error_text:
                            st.error(
                                "YouTube requires a signed-in Chrome session. Sign in "
                                "to YouTube in Chrome, then retry."
                            )
                        elif "Failed to decrypt with DPAPI" in error_text:
                            st.error(
                                "Windows could not decrypt Chrome's protected cookies. "
                                "yt-dlp cannot use this Chrome session on this setup."
                            )
                            st.caption(
                                "This DPAPI issue is not fixed by closing Chrome. The "
                                "app cannot bypass it or create a signed-in session."
                            )
                        elif (
                            "Could not copy" in error_text
                            and "cookie database" in error_text
                        ):
                            st.error(
                                "Windows could not copy Chrome's cookie database. "
                                "Chrome may still be running in the background."
                            )
                            st.caption(
                                "Save any open work, fully exit Chrome, and end any "
                                "remaining chrome.exe processes in Task Manager. If "
                                "Chrome keeps restarting, turn off its background "
                                "apps in Settings > System."
                            )
                        else:
                            st.error(f"Download failed: {error_text}")
                        with st.expander("Technical details"):
                            st.code(error_text)
                    except (OSError, ValueError) as error:
                        progress.empty()
                        st.error(f"Download failed: {error}")

    st.divider()
    st.header("Downloaded videos")

    try:
        library_dir = (
            DEFAULT_DOWNLOAD_DIR
            if client_windows_path
            else resolve_download_directory(output_text)
        )
    except (OSError, ValueError):
        library_dir = DEFAULT_DOWNLOAD_DIR

    with st.expander("Clear server cache and downloaded videos"):
        st.caption(
            "This clears this app's Streamlit caches and deletes supported video "
            "files in the selected server folder. If other sessions use that "
            "folder, their videos will be deleted too."
        )
        confirm_clear = st.checkbox(
            "I understand this clears the selected server folder.",
            key="confirm_clear_server_data",
        )
        if st.button(
            "Clear server cache and downloaded videos",
            key="clear_server_data",
        ):
            if not confirm_clear:
                st.error("Confirm the server-folder cleanup before continuing.")
            else:
                try:
                    removed_count = clear_downloads(library_dir)
                    st.cache_data.clear()
                    st.cache_resource.clear()
                    st.session_state["preview_video"] = None
                    st.success(
                        "Cleared Streamlit caches and removed "
                        f"{removed_count} downloaded video"
                        f"{'' if removed_count == 1 else 's'}."
                    )
                except OSError as error:
                    st.error(
                        "Could not completely clear server data. Some videos may "
                        f"already have been removed: {error}"
                    )

    try:
        videos = list_videos(library_dir)
    except OSError as error:
        st.error(f"Could not read the selected folder: {error}")
        videos = []

    video_count = len(videos)
    if os.name == "nt":
        st.caption(
            f"{video_count} video{'s' if video_count != 1 else ''} in "
            f"`{library_dir}`"
        )
    else:
        st.caption(
            f"Server storage location: `{library_dir.name or 'server root'}/` "
            f"({video_count} video{'s' if video_count != 1 else ''}; "
            "not on your computer)."
        )

    st.session_state.setdefault("preview_video", None)
    selected_video = st.session_state["preview_video"]
    video_paths = {str(video.resolve()) for video in videos}
    if selected_video not in video_paths:
        st.session_state["preview_video"] = None
        selected_video = None

    if selected_video is not None:
        selected_path = Path(selected_video)
        st.video(
            selected_path,
            alt=f"Preview of {selected_path.stem}",
            width=480,
        )

    if not videos:
        st.info("No videos found in this folder yet.")
    else:
        for video in videos:
            video_key = str(video.resolve())
            with st.container(border=True):
                details, file_action, preview_action = st.columns(
                    [5, 1.6, 1.2],
                    vertical_alignment="center",
                )
                details.text(video.name)
                size_mb = video.stat().st_size / (1024 * 1024)
                details.caption(f"{video.suffix[1:].upper()} | {size_mb:.1f} MB")

                if file_action.checkbox(
                    "Select",
                    key=f"select_download_{video_key}",
                ):
                    file_action.download_button(
                        "Download",
                        data=video.read_bytes(),
                        file_name=video.name,
                        mime=mimetypes.guess_type(video.name)[0]
                        or "application/octet-stream",
                        key=f"download_file_{video_key}",
                    )

                is_selected = st.session_state["preview_video"] == video_key
                if preview_action.button(
                    "Close preview" if is_selected else "Preview",
                    key=f"preview_{video_key}",
                    icon=":material/close:" if is_selected else ":material/play_arrow:",
                ):
                    st.session_state["preview_video"] = (
                        None if is_selected else video_key
                    )
                    st.rerun()
