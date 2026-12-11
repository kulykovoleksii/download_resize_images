import argparse
import csv
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Protocol

import requests
from PIL import Image, ImageOps, UnidentifiedImageError


DEFAULT_HEADERS = {"User-Agent": "Mozilla/5.0"}


class HttpClient(Protocol):
    def get(self, url: str, **kwargs: object) -> requests.Response:
        ...


@dataclass(frozen=True)
class ProcessorConfig:
    csv_path: Path = Path("import.csv")
    source_folder: Path = Path("source")
    target_folder: Path = Path("target")
    error_log: Path = Path("error.log")
    target_size: tuple[int, int] = (560, 399)
    timeout_seconds: int = 20
    has_header: bool = False


class ImageProcessor:
    def __init__(
        self,
        config: ProcessorConfig,
        http_client: HttpClient | None = None,
    ) -> None:
        self.config = config
        self.http_client = http_client or requests

    def resize_and_crop(self, original_image: Image.Image) -> Image.Image:
        """Resize and crop an image to cover the configured dimensions."""
        return ImageOps.fit(
            original_image.convert("RGB"),
            self.config.target_size,
            method=Image.Resampling.LANCZOS,
        )

    def log_error(self, message: str) -> None:
        """Append an error message to the configured error log."""
        with self.config.error_log.open("a", encoding="utf-8") as error_file:
            error_file.write(f"{message}\n")

    def download_and_process(self, url: str, filename: str) -> bool:
        """Download one image and save its original and processed versions."""
        print(f"Downloading image: {url}")

        try:
            response = self.http_client.get(
                url,
                headers=DEFAULT_HEADERS,
                timeout=self.config.timeout_seconds,
            )
            response.raise_for_status()
            self._save_image(url, filename, response.content)
            return True
        except requests.RequestException as exc:
            self.log_error(f"Failed to download image {url}: {exc}")
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            self.log_error(f"An error occurred while processing {url}: {exc}")

        return False

    def _save_image(self, url: str, filename: str, image_bytes: bytes) -> None:
        self.config.source_folder.mkdir(parents=True, exist_ok=True)
        self.config.target_folder.mkdir(parents=True, exist_ok=True)

        source_path = self.config.source_folder / filename
        source_path.write_bytes(image_bytes)

        with Image.open(BytesIO(image_bytes)) as image:
            processed_image = self.resize_and_crop(image)
            target_path = self.config.target_folder / filename
            processed_image.save(target_path, format="JPEG", quality=90)

        print(f"Image processed and saved as {target_path}")

    def process_csv(self) -> tuple[int, int]:
        """Process image URLs from the configured CSV file."""
        self.config.error_log.touch()
        success_count = 0
        failure_count = 0

        with self.config.csv_path.open("r", encoding="utf-8") as csvfile:
            rows = csv.reader(csvfile, delimiter=";")
            if self.config.has_header:
                next(rows, None)

            for index, row in enumerate(rows, start=1):
                if not row:
                    continue

                url = row[-1].strip()
                if not url:
                    self.log_error(f"Missing image URL in CSV row {index}")
                    failure_count += 1
                    continue

                print(f"\nProcessing image {index}: {url}")
                filename = f"car_{index}.jpg"
                if self.download_and_process(url, filename):
                    success_count += 1
                else:
                    failure_count += 1

        return success_count, failure_count


def resize_and_crop_image(
    original_image: Image.Image,
    target_width: int = 560,
    target_height: int = 399,
) -> Image.Image:
    """Compatibility wrapper for the image resizing helper."""
    config = ProcessorConfig(target_size=(target_width, target_height))
    return ImageProcessor(config).resize_and_crop(original_image)


def download_and_process_image(
    url: str,
    filename: str,
    source_folder: str | Path = "source",
    target_folder: str | Path = "target",
    error_log: str | Path = "error.log",
    timeout: int = 20,
    session: HttpClient | None = None,
) -> bool:
    """Compatibility wrapper for downloading and processing one image."""
    config = ProcessorConfig(
        source_folder=Path(source_folder),
        target_folder=Path(target_folder),
        error_log=Path(error_log),
        timeout_seconds=timeout,
    )
    return ImageProcessor(config, session).download_and_process(url, filename)


def process_csv(
    csv_filename: str | Path,
    source_folder: str | Path = "source",
    target_folder: str | Path = "target",
    error_log: str | Path = "error.log",
    has_header: bool = False,
    session: HttpClient | None = None,
) -> tuple[int, int]:
    """Compatibility wrapper for processing a CSV file."""
    config = ProcessorConfig(
        csv_path=Path(csv_filename),
        source_folder=Path(source_folder),
        target_folder=Path(target_folder),
        error_log=Path(error_log),
        has_header=has_header,
    )
    return ImageProcessor(config, session).process_csv()


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Download and resize images listed in a semicolon-separated CSV file."
    )
    parser.add_argument("csv_filename", nargs="?", default="import.csv")
    parser.add_argument("--source", default="source", help="Directory for original images")
    parser.add_argument("--target", default="target", help="Directory for processed images")
    parser.add_argument("--error-log", default="error.log", help="Path to the error log")
    parser.add_argument("--has-header", action="store_true", help="Skip the first CSV row")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    print(f"Starting to process the file: {args.csv_filename}")
    config = ProcessorConfig(
        csv_path=Path(args.csv_filename),
        source_folder=Path(args.source),
        target_folder=Path(args.target),
        error_log=Path(args.error_log),
        has_header=args.has_header,
    )
    success_count, failure_count = ImageProcessor(config).process_csv()
    print(
        f"File processing completed: "
        f"{success_count} succeeded, {failure_count} failed."
    )


if __name__ == "__main__":
    main()
