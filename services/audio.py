import os
import time
import requests

from urllib.parse import urlparse, unquote

MAX_AUDIO_SIZE = 100 * 1024 * 1024
MAX_DOWNLOAD_SECONDS = 180

# Chỉ cho phép các domain lưu trữ audio tin cậy.
ALLOWED_AUDIO_HOSTS = {
    host.strip().lower()
    for host in os.getenv("AUDIO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
}


def download_audio_url(url: str, folder: str):

    parsed = urlparse(url)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in ALLOWED_AUDIO_HOSTS
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
    ):
        raise ValueError("Audio URL is not allowed")

    filename = os.path.basename(unquote(parsed.path))
    name, extension = os.path.splitext(filename)

    allowed_extensions = [
        ".mp3",
        ".wav",
        ".m4a",
        ".ogg",
        ".webm",
        ".aac",
        ".flac",
        ".mp4"
    ]

    if extension.lower() not in allowed_extensions:
        extension = ".audio"

    audio_path = os.path.join(
        folder,
        f"audio{extension}"
    )

    started_at = time.monotonic()

    with requests.Session() as session:

        session.trust_env = False

        with session.get(
            url,
            stream=True,
            timeout=(10, 30),
            allow_redirects=False
        ) as response:

            if response.status_code != 200:
                raise ValueError("Cannot download audio")

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if (
                "text/html" in content_type
                or "application/json" in content_type
            ):
                raise ValueError("URL does not return audio")

            content_length = response.headers.get(
                "Content-Length"
            )

            if (
                content_length
                and int(content_length) > MAX_AUDIO_SIZE
            ):
                raise ValueError("Audio exceeds 100MB")

            downloaded = 0

            with open(audio_path, "wb") as file:

                for chunk in response.iter_content(
                    chunk_size=65536
                ):
                    if not chunk:
                        continue

                    downloaded += len(chunk)

                    if downloaded > MAX_AUDIO_SIZE:
                        raise ValueError("Audio exceeds 100MB")

                    if (
                        time.monotonic() - started_at
                        > MAX_DOWNLOAD_SECONDS
                    ):
                        raise ValueError("Download timeout")

                    file.write(chunk)

    if downloaded == 0:
        raise ValueError("Audio file is empty")

    return {
        "title": name or "Audio lesson",
        "audio_url": url,
        "audio_path": audio_path
    }