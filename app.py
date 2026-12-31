from pathlib import Path
import tempfile

import streamlit as st

from youtube_downloader import download


st.set_page_config(
    page_title="YouTube Downloader",
    page_icon="▶",
    layout="wide",
)

st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(ellipse at 50% 0%, rgba(115, 70, 145, 0.24), transparent 48%),
            linear-gradient(180deg, #11162f 0%, #090d20 72%);
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    [data-testid="stAppViewContainer"]::before {
        content: "";
        position: fixed;
        z-index: 0;
        top: -6rem;
        left: 50%;
        width: min(42vw, 38rem);
        height: min(42vw, 38rem);
        min-width: 20rem;
        min-height: 20rem;
        transform: translateX(-50%);
        border-radius: 50%;
        pointer-events: none;
        opacity: 0.72;
        background:
            repeating-linear-gradient(
                to bottom,
                transparent 0 20px,
                #11162f 21px 28px
            ),
            linear-gradient(180deg, #ffe7a6 0%, #ff9c9f 36%, #cc68b4 68%, #6259c7 100%);
        filter: drop-shadow(0 0 70px rgba(255, 119, 165, 0.24));
    }
    [data-testid="stMain"] > div {
        position: relative;
        z-index: 1;
    }
    .stApp, [data-testid="stMarkdownContainer"], label, h1, h2, h3, p {
        color: #f5efff !important;
    }
    body, input, button {
        font-family: "Segoe UI", Arial, sans-serif;
    }
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stCaptionContainer"] {
        color: #e4dcef !important;
        font-size: 1rem;
        line-height: 1.55;
    }
    label {
        font-size: 1rem !important;
        font-weight: 600 !important;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(17, 22, 47, 0.76);
        border-color: rgba(255, 184, 199, 0.2);
        backdrop-filter: blur(10px);
    }
    .stButton > button, .stDownloadButton > button {
        border: 1px solid rgba(255, 184, 199, 0.45);
        border-radius: 0.7rem;
        color: white;
        background: linear-gradient(110deg, #bb548f, #7257c7);
    }
    [data-testid="stTextInputRootElement"] {
        border: 1px solid rgba(255, 184, 199, 0.3) !important;
        background-color: rgba(17, 22, 47, 0.9) !important;
    }
    [data-testid="stTextInputField"] {
        color: #ffffff !important;
        background-color: transparent !important;
        font-size: 1rem !important;
        font-weight: 500 !important;
    }
    [data-testid="stTextInputField"]::placeholder {
        color: #d8d2e6 !important;
        opacity: 1;
    }
    [data-testid="stSelectbox"] > label {
        color: #ffffff !important;
    }
    [data-testid="stSelectbox"] .react-aria-ComboBox > div {
        border: 1px solid rgba(255, 184, 199, 0.3) !important;
        background: rgba(17, 22, 47, 0.95) !important;
    }
    [data-testid="stSelectbox"] input {
        color: #ffffff !important;
        font-size: 1rem !important;
    }
    [data-testid="stAlertContainer"] {
        border: 1px solid rgba(255, 184, 199, 0.25);
        background: rgba(27, 32, 62, 0.96) !important;
        color: #f5efff !important;
    }
    [data-testid="stAlertContainer"] p,
    [data-testid="stAlertContainer"] code {
        color: #f5efff !important;
    }
    [data-testid="stAlertContainer"] code {
        background: rgba(255, 255, 255, 0.1);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        border-color: #ffe0a8;
        color: white;
        background: linear-gradient(110deg, #d5669d, #8269df);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("YouTube Video Downloader")
st.caption("Download a YouTube video at the highest quality available.")

url = st.text_input(
    "YouTube URL",
    placeholder="https://www.youtube.com/watch?v=...",
)

default_output = Path(tempfile.gettempdir()) / "youtube_downloads"
output_text = st.text_input(
    "Download folder",
    value=str(default_output),
)

uploaded_cookies = st.file_uploader(
    "YouTube cookies (optional)",
    type=["txt"],
    help=(
        "For restricted videos, upload a Netscape-format cookie export. "
        "Sign into YouTube in a normal browser session, export cookies with "
        "Get cookies.txt LOCALLY, and upload only that cookies.txt file. "
        "Do not share account passwords or private cookie files publicly."
    ),
)

cookies_text = None
if uploaded_cookies is not None:
    try:
        cookies_text = uploaded_cookies.getvalue().decode("utf-8-sig")
    except UnicodeDecodeError:
        st.error("The cookie file must be UTF-8 text in Netscape format.")

    is_netscape = (
        cookies_text is not None
        and "# Netscape HTTP Cookie File" in cookies_text
    )
    has_youtube_cookie = cookies_text is not None and (
        "\n.youtube.com\t" in f"\n{cookies_text}"
        or "\nyoutube.com\t" in f"\n{cookies_text}"
    )
    if not is_netscape or not has_youtube_cookie:
        st.error(
            "This does not look like a valid YouTube Netscape cookies file. "
            "Export it from an account that is currently signed into YouTube."
        )
        cookies_text = None
else:
    try:
        cookies_text = st.secrets.get("YOUTUBE_COOKIES")
    except Exception:
        cookies_text = None

download_button = st.button(
    "Download highest quality",
    type="primary",
    disabled=not url.strip(),
)

if download_button:
    progress_bar = st.progress(0)
    status = st.empty()

    def update_progress(progress: dict) -> None:
        if progress.get("status") == "downloading":
            downloaded = progress.get("downloaded_bytes", 0)
            total = progress.get("total_bytes") or progress.get("total_bytes_estimate")
            if total:
                progress_bar.progress(min(downloaded / total, 1.0))
            status.text(progress.get("_default_template", "Downloading..."))
        elif progress.get("status") == "finished":
            progress_bar.progress(1.0)
            status.text("Download complete. Processing metadata...")

    try:
        with st.spinner("Downloading video..."):
            output_file = download(
                url.strip(),
                Path(output_text).expanduser(),
                update_progress,
                cookies_text=cookies_text,
            )

        progress_bar.progress(1.0)
        status.success("Download complete")
        st.write(f"Saved to: `{output_file}`")

        if output_file.exists():
            st.download_button(
                "Save a copy from this browser",
                data=output_file.read_bytes(),
                file_name=output_file.name,
                mime="video/mp4",
            )
    except Exception as error:
        progress_bar.empty()
        error_text = str(error)
        if "HTTP Error 403" in error_text:
            status.error(
                "YouTube refused the selected stream (HTTP 403). Restricted "
                "videos may require a Netscape-format cookie upload. If this "
                "public video is still blocked, YouTube may be rejecting this "
                "cloud server's IP address."
            )
            st.caption(f"Details: {error_text}")
        elif "Sign in to confirm" in error_text or "not a bot" in error_text:
            status.error(
                "YouTube requires a valid signed-in cookie session. Export fresh "
                "YouTube cookies in Netscape format, upload them below the URL "
                "field, and retry. Cookies expire and may stop working."
            )
            st.caption(f"Details: {error_text}")
        elif "Requested format is not available" in error_text:
            status.error(
                "YouTube did not provide a downloadable stream. If the video "
                "requires sign-in, upload a fresh Netscape-format YouTube cookie "
                "file and retry. Private, age-restricted, or region-restricted "
                "videos may remain unavailable."
            )
            st.caption(f"Details: {error_text}")
        else:
            status.error(f"Download failed: {error_text}")

st.divider()
st.header("Your video library")

library_dir = Path(output_text).expanduser()
video_extensions = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v"}
videos = sorted(
    (
        video
        for video in library_dir.iterdir()
        if library_dir.is_dir()
        and video.is_file()
        and video.suffix.lower() in video_extensions
    ),
    key=lambda video: video.stat().st_mtime,
    reverse=True,
) if library_dir.is_dir() else []

if not videos:
    st.info(f"No videos found in `{library_dir}` yet.")
else:
    selected_video = st.session_state.get("preview_video")
    if selected_video and Path(selected_video) in videos:
        preview_columns = st.columns([1, 2, 1])
        with preview_columns[1]:
            st.subheader(Path(selected_video).stem)
            st.video(
                selected_video,
                width=480,
                alt=Path(selected_video).stem,
            )

    for video in videos:
        with st.container(border=True):
            details, action = st.columns([5, 1])
            details.markdown(f"**{video.stem}**")
            details.caption(f"{video.suffix[1:].upper()} · {video.stat().st_size / (1024 * 1024):.1f} MB")
            if action.button("▶ Preview", key=f"preview_{video.name}"):
                st.session_state["preview_video"] = str(video)
                st.rerun()
