import tempfile
import unittest
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

from download_resize_images import ImageProcessor, ProcessorConfig


class FakeResponse:
    def __init__(self, content: bytes, status_code: int = 200) -> None:
        self.content = content
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeHttpClient:
    def __init__(self, responses: dict[str, FakeResponse]) -> None:
        self.responses = responses

    def get(self, url: str, **kwargs: object) -> FakeResponse:
        return self.responses[url]


def create_test_image() -> bytes:
    output = BytesIO()
    Image.new("RGB", (100, 50), "red").save(output, format="PNG")
    return output.getvalue()


class ImageProcessorTests(unittest.TestCase):
    def test_resize_and_crop_returns_configured_size(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            config = ProcessorConfig(
                target_size=(320, 180),
                source_folder=Path(temporary_directory) / "source",
                target_folder=Path(temporary_directory) / "target",
                error_log=Path(temporary_directory) / "error.log",
            )
            processor = ImageProcessor(config)

            result = processor.resize_and_crop(Image.new("RGB", (640, 200)))

            self.assertEqual((320, 180), result.size)

    def test_download_saves_original_and_resized_images(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            url = "https://example.com/image.png"
            config = ProcessorConfig(
                source_folder=root / "source",
                target_folder=root / "target",
                error_log=root / "error.log",
            )
            processor = ImageProcessor(
                config,
                FakeHttpClient({url: FakeResponse(create_test_image())}),
            )

            result = processor.download_and_process(url, "image.jpg")

            self.assertTrue(result)
            self.assertTrue((config.source_folder / "image.jpg").exists())
            self.assertTrue((config.target_folder / "image.jpg").exists())
            with Image.open(config.target_folder / "image.jpg") as image:
                self.assertEqual((560, 399), image.size)

    def test_process_csv_counts_success_and_missing_url(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            csv_path = root / "images.csv"
            url = "https://example.com/image.png"
            csv_path.write_text(
                f"Name;{url}\nMissing;\n",
                encoding="utf-8",
            )
            config = ProcessorConfig(
                csv_path=csv_path,
                source_folder=root / "source",
                target_folder=root / "target",
                error_log=root / "error.log",
            )
            processor = ImageProcessor(
                config,
                FakeHttpClient({url: FakeResponse(create_test_image())}),
            )

            result = processor.process_csv()

            self.assertEqual((1, 1), result)
            self.assertIn(
                "Missing image URL",
                config.error_log.read_text(encoding="utf-8"),
            )

    def test_download_failure_is_logged_and_not_saved(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            url = "https://example.com/missing.png"
            config = ProcessorConfig(
                source_folder=root / "source",
                target_folder=root / "target",
                error_log=root / "error.log",
            )
            processor = ImageProcessor(
                config,
                FakeHttpClient({url: FakeResponse(b"", status_code=404)}),
            )

            result = processor.download_and_process(url, "missing.jpg")

            self.assertFalse(result)
            self.assertIn(
                "Failed to download image",
                config.error_log.read_text(encoding="utf-8"),
            )


if __name__ == "__main__":
    unittest.main()
