# youtube_downloader

A Streamlit app for downloading YouTube videos.

## Run locally

```powershell
.\project_daddy\Scripts\python.exe -m pip install -r requirements.txt
.\project_daddy\Scripts\python.exe -m streamlit run app.py
```

## Deploy

Deploy `app.py` on Streamlit Community Cloud from the GitHub repository.

## YouTube sign-in

When YouTube requires sign-in, run the app locally and select a browser where
you are signed into YouTube. Fully quit that browser before downloading;
closing its window may leave background processes holding its session data.
A hosted deployment cannot access the browser session on your computer, and
some videos may still be unavailable because of account, age, region, or
network restrictions.
