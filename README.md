# youtube_downloader

A Streamlit app for downloading YouTube videos.

## Run locally

```powershell
.\project_daddy\Scripts\python.exe -m pip install -r requirements.txt
.\project_daddy\Scripts\python.exe -m streamlit run app.py
```

## Deploy

Deploy `app.py` on Streamlit Community Cloud from the GitHub repository.

## YouTube bot checks

Some videos require a signed-in YouTube cookie session. Upload a fresh
Netscape-format `cookies.txt` export in the app. Keep the file private:
it grants access to your YouTube session.
