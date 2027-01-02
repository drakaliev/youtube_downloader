import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from yt_dlp.utils import DownloadError


class StreamlitAppTests(unittest.TestCase):
    def test_root_deployment_entrypoint_runs_youtube_downloader_2(self) -> None:
        app_path = Path(__file__).resolve().parents[2] / "app.py"

        app = AppTest.from_file(app_path).run()

        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, "YouTube video downloader")
        self.assertEqual(len(app.get("file_uploader")), 1)

    def test_library_preview_renders_above_download_list(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            video = folder / "sample.mp4"
            video.write_bytes(b"sample video bytes")

            app = AppTest.from_file(
                Path(__file__).resolve().parents[1] / "streamlit_app.py"
            ).run()
            self.assertEqual(len(app.link_button), 1)
            app.text_input(key="youtube_url").set_value("https://example.com/video")
            app.text_input(key="download_folder").set_value(str(folder))
            app.form_submit_button[0].click().run()

            self.assertFalse(app.exception)
            preview_button = next(
                button for button in app.button if button.label == "Preview"
            )
            preview_button.click().run()

            self.assertFalse(app.exception)
            self.assertEqual(len(app.get("video")), 1)
            elements = list(app.main)
            preview_position = next(
                index
                for index, element in enumerate(elements)
                if element.type == "video"
            )
            filename_position = next(
                index
                for index, element in enumerate(elements)
                if getattr(element, "value", None) == "sample.mp4"
            )
            self.assertLess(preview_position, filename_position)

    def test_each_download_can_be_selected_for_browser_download(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            video = folder / "sample.mp4"
            video.write_bytes(b"sample video bytes")
            app_path = Path(__file__).resolve().parents[1] / "streamlit_app.py"

            with patch("youtube_downloader.download_video", return_value=video):
                app = AppTest.from_file(app_path).run()
                app.text_input(key="youtube_url").set_value(
                    "https://www.youtube.com/watch?v=abc123"
                )
                app.text_input(key="download_folder").set_value(str(folder))
                app.form_submit_button[0].click().run()

            self.assertFalse(app.exception)
            video_key = str(video.resolve())
            self.assertEqual(len(app.get("download_button")), 0)
            app.checkbox(key=f"select_download_{video_key}").check().run()
            self.assertEqual(len(app.get("download_button")), 1)

    def test_clear_server_data_removes_video_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            video = folder / "sample.mp4"
            video.write_bytes(b"sample video bytes")

            app_path = Path(__file__).resolve().parents[1] / "streamlit_app.py"
            app = AppTest.from_file(app_path).run()
            app.text_input(key="download_folder").set_value(str(folder)).run()
            app.checkbox(key="confirm_clear_server_data").check()
            app.button(key="clear_server_data").click().run()

            self.assertFalse(app.exception)
            self.assertFalse(video.exists())
            self.assertIn("removed 1 downloaded video", app.success[0].value)

    def test_chrome_cookie_lock_shows_actionable_guidance(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            app_path = Path(__file__).resolve().parents[1] / "streamlit_app.py"
            with patch(
                "youtube_downloader.download_video",
                side_effect=DownloadError("Could not copy Chrome cookie database"),
            ):
                app = AppTest.from_file(app_path).run()
                app.text_input(key="youtube_url").set_value(
                    "https://www.youtube.com/watch?v=abc123"
                )
                app.text_input(key="download_folder").set_value(temporary_directory)
                app.form_submit_button[0].click().run()

            self.assertFalse(app.exception)
            self.assertIn("Chrome may still be running in the background", app.error[0].value)
            self.assertTrue(
                any("chrome.exe" in caption.value for caption in app.caption)
            )

    def test_dpapi_error_explains_chrome_session_is_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            app_path = Path(__file__).resolve().parents[1] / "streamlit_app.py"
            with patch(
                "youtube_downloader.download_video",
                side_effect=DownloadError("Failed to decrypt with DPAPI"),
            ):
                app = AppTest.from_file(app_path).run()
                app.text_input(key="youtube_url").set_value(
                    "https://www.youtube.com/watch?v=abc123"
                )
                app.text_input(key="download_folder").set_value(temporary_directory)
                app.form_submit_button[0].click().run()

            self.assertFalse(app.exception)
            self.assertIn("yt-dlp cannot use this Chrome session", app.error[0].value)
            self.assertTrue(
                any("cannot bypass it" in caption.value for caption in app.caption)
            )
