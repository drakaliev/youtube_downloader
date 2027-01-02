# YouTube Downloader 2

A local Streamlit app for downloading a YouTube video to a folder you choose
and previewing downloaded videos in the library.

## Run locally

From this directory:

```powershell
uv sync
uv run streamlit run streamlit_app.py
```

Enter a YouTube video URL and enter or paste a local destination folder, such
as `C:/Downloads`, then choose **Download video**. The app creates the folder
if needed and lists supported video files in that folder. Choose **Preview**
beside a video to open its player inline.

If YouTube requires sign-in, upload a Netscape-format YouTube `cookies.txt`
file with the download controls. Cookies grant access to your account; upload them
only to an app you control. The uploaded file remains in the active Streamlit
session until removed or the session ends. During download, the app uses a
temporary server file and deletes it afterward. Without an uploaded file, the
app attempts to use the local Chrome session.

The **Clear server cache and downloaded videos** control clears Streamlit
caches and removes supported video files from the selected folder. This folder
is on the machine running Streamlit; on a hosted deployment it is on the
server, not your computer. Hosted files are listed under a generic server
folder label. Select a video to show its **Download** button; the browser
controls the local destination. YouTube may not make some videos available.
Download only videos you have permission to save.
