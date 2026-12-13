from app.core.http_client import HttpClient


class BasePlatform:
    name = "Unknown"
    key = "unknown"

    def __init__(self):
        self.http = HttpClient()

    def get_games(self, check_cancel=lambda: None):
        raise NotImplementedError

    def get_files(self, game):
        raise NotImplementedError

    def download_file(
        self, file_info, directory, progress=None,
        check_cancel=lambda: None,
    ):
        return self.http.download(
            file_info["url"],
            directory,
            progress=progress,
            referer=file_info.get("referer"),
            check_cancel=check_cancel,
        )
