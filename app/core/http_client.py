import re
import time
from pathlib import Path
from urllib.parse import urlparse, unquote

import requests


BASE_URL = "https://www.emu-land.net"


class HttpClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) "
                "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
            ),
        })

    def get_text(self, url, referer=None):
        headers = {}
        if referer:
            headers["Referer"] = referer

        response = self.session.get(
            url, headers=headers, timeout=30
        )
        response.raise_for_status()
        return response.text

    def download(self, url, directory, progress=None, referer=None):
        directory = Path(directory).expanduser()
        directory.mkdir(parents=True, exist_ok=True)

        headers = {}
        if referer:
            headers["Referer"] = referer

        with self.session.get(
            url, headers=headers, stream=True, timeout=(20, 90)
        ) as response:
            response.raise_for_status()

            filename = unquote(
                Path(urlparse(response.url).path).name
            )

            filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", filename)
            filename = filename.strip(" .")

            if not filename:
                filename = "download.bin"

            destination = directory / filename

            if destination.exists():
                stem = destination.stem
                suffix = destination.suffix
                number = 1
                while destination.exists():
                    destination = directory / f"{stem}_{number}{suffix}"
                    number += 1

            total = int(response.headers.get("Content-Length", 0))
            received = 0

            try:
                with destination.open("wb") as file:
                    for chunk in response.iter_content(128 * 1024):
                        if not chunk:
                            continue

                        file.write(chunk)
                        received += len(chunk)

                        if progress and total:
                            progress(min(100, int(received * 100 / total)))

                if progress:
                    progress(100)

            except Exception:
                destination.unlink(missing_ok=True)
                raise

        return str(destination)

    def close(self):
        self.session.close()
