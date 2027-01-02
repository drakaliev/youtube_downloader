import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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


class YoutubeDownloaderTests(unittest.TestCase):
    COOKIE_TEXT = (
        "# Netscape HTTP Cookie File\n"
        ".youtube.com\tTRUE\t/\tTRUE\t0\tVISITOR_INFO1_LIVE\tsecret\n"
    )

    def test_accepts_youtube_video_urls(self) -> None:
        self.assertTrue(is_youtube_url("https://www.youtube.com/watch?v=abc123"))
        self.assertTrue(is_youtube_url("https://youtu.be/abc123"))
        self.assertTrue(is_youtube_url("https://music.youtube.com/watch?v=abc123"))

    def test_rejects_non_youtube_urls(self) -> None:
        self.assertFalse(is_youtube_url("https://youtube.com.evil.example/watch?v=abc"))
        self.assertFalse(is_youtube_url("ftp://youtube.com/watch?v=abc"))
        self.assertFalse(is_youtube_url("https://youtube.com/"))

    def test_lists_supported_video_files_newest_first(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            older = folder / "older.mp4"
            newer = folder / "newer.WEBM"
            ignored = folder / "notes.txt"
            for path in (older, newer, ignored):
                path.touch()

            os.utime(older, (1, 1))
            os.utime(newer, (2, 2))

            self.assertEqual(list_videos(folder), [newer, older])

    def test_missing_library_folder_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            self.assertEqual(
                list_videos(Path(temporary_directory) / "not-created"),
                [],
            )

    def test_clear_downloads_removes_only_supported_video_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            video = folder / "video.mp4"
            notes = folder / "notes.txt"
            video.touch()
            notes.touch()

            self.assertEqual(clear_downloads(folder), 1)
            self.assertFalse(video.exists())
            self.assertTrue(notes.exists())

    def test_validates_youtube_netscape_cookie_file(self) -> None:
        validate_cookie_text(self.COOKIE_TEXT)

        with self.assertRaisesRegex(ValueError, "does not contain YouTube cookies"):
            validate_cookie_text(
                "# Netscape HTTP Cookie File\n"
                ".example.com\tTRUE\t/\tTRUE\t0\tSESSION\tsecret\n"
            )

    def test_resolves_custom_local_folder_string(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory) / "custom downloads"

            resolved = resolve_download_directory(str(folder))

            self.assertEqual(resolved, folder.resolve())

    def test_rejects_empty_local_folder_string(self) -> None:
        with self.assertRaisesRegex(ValueError, "Choose a local folder"):
            resolve_download_directory("   ")

    def test_recognizes_absolute_windows_download_paths(self) -> None:
        self.assertTrue(is_windows_absolute_path(r"P:\Downloads\Videos"))
        self.assertTrue(is_windows_absolute_path("C:/Downloads"))
        self.assertFalse(is_windows_absolute_path("/tmp/downloads"))

    def test_download_returns_the_requested_output_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory) / "downloads"
            expected_file = folder / "video.mp4"
            with patch("youtube_downloader.YoutubeDL") as youtube_dl:
                ydl = youtube_dl.return_value.__enter__.return_value
                ydl.extract_info.return_value = {
                    "requested_downloads": [{"filepath": str(expected_file)}]
                }

                result = download_video(
                    " https://www.youtube.com/watch?v=abc123 ",
                    folder,
                )

            self.assertEqual(result, expected_file.resolve())
            self.assertTrue(folder.is_dir())
            ydl.extract_info.assert_called_once_with(
                "https://www.youtube.com/watch?v=abc123",
                download=True,
            )

    def test_download_uses_chrome_browser_session_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory) / "downloads"
            with patch("youtube_downloader.YoutubeDL") as youtube_dl:
                ydl = youtube_dl.return_value.__enter__.return_value
                ydl.extract_info.return_value = {
                    "requested_downloads": [
                        {"filepath": str(folder / "video.mp4")}
                    ]
                }

                download_video(
                    "https://www.youtube.com/watch?v=abc123",
                    folder,
                )

            options = youtube_dl.call_args.args[0]
            self.assertEqual(options["cookiesfrombrowser"], ("chrome",))

    def test_download_uses_and_removes_temporary_cookie_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory) / "downloads"
            expected_file = folder / "video.mp4"
            with patch("youtube_downloader.YoutubeDL") as youtube_dl:
                ydl = youtube_dl.return_value.__enter__.return_value
                ydl.extract_info.return_value = {
                    "requested_downloads": [{"filepath": str(expected_file)}]
                }

                def assert_cookie_file_during_download(
                    url: str,
                    download: bool,
                ) -> dict[str, list[dict[str, str]]]:
                    options = youtube_dl.call_args.args[0]
                    cookie_file = Path(options["cookiefile"])
                    self.assertTrue(cookie_file.is_file())
                    self.assertEqual(
                        cookie_file.read_text(encoding="utf-8"),
                        self.COOKIE_TEXT,
                    )
                    self.assertNotIn("cookiesfrombrowser", options)
                    return {
                        "requested_downloads": [{"filepath": str(expected_file)}]
                    }

                ydl.extract_info.side_effect = assert_cookie_file_during_download

                result = download_video(
                    "https://www.youtube.com/watch?v=abc123",
                    folder,
                    cookies_text=self.COOKIE_TEXT,
                )

            self.assertEqual(result, expected_file.resolve())
            cookie_file = Path(youtube_dl.call_args.args[0]["cookiefile"])
            self.assertFalse(cookie_file.exists())

    def test_download_removes_temporary_cookie_file_after_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            with patch("youtube_downloader.YoutubeDL") as youtube_dl:
                ydl = youtube_dl.return_value.__enter__.return_value
                ydl.extract_info.side_effect = DownloadError("download failed")

                with self.assertRaises(DownloadError):
                    download_video(
                        "https://www.youtube.com/watch?v=abc123",
                        Path(temporary_directory),
                        cookies_text=self.COOKIE_TEXT,
                    )

            cookie_file = Path(youtube_dl.call_args.args[0]["cookiefile"])
            self.assertFalse(cookie_file.exists())


if __name__ == "__main__":
    unittest.main()
