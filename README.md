# youtube_downloader

A Streamlit app for downloading YouTube videos.

## Run locally

```powershell
.\project_daddy\Scripts\python.exe -m pip install -r requirements.txt
.\project_daddy\Scripts\python.exe -m streamlit run app.py
```

## Deploy

Deploy `app.py` on Streamlit Community Cloud from the GitHub repository. The
root entry point launches the `youtube_downloader_2` app.

The app accepts an optional Netscape-format YouTube `cookies.txt` upload.
Cookies are sensitive account credentials: upload them only to an app you
control. Uploaded cookie contents remain in the active Streamlit session until
removed or the session ends; the temporary file used during download is
deleted afterward. The app's **Clear server cache and downloaded videos**
control clears Streamlit caches and supported video files in the selected
server folder. Hosted files appear under a generic server-folder label, with a
checkbox and download button for each video. The browser controls where files
are saved locally; hosted paths cannot write directly to your computer.

Some videos may remain unavailable because of account, age, region, or
network restrictions. Only download videos you have permission to save.
