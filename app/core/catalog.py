"""Локальный каталог, собранный из сохранённых пользователем страниц."""

import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

from app.core.errors import UnexpectedContentError
from app.core.http_client import check_blocked, looks_like_html

DEFAULT_DATABASE = (
    Path.home() / ".local/share/emuland-downloader/catalog.db"
)


class Catalog:
    def __init__(self, path=DEFAULT_DATABASE):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._execute(
            "CREATE TABLE IF NOT EXISTS games ("
            "platform TEXT, id TEXT, name TEXT, url TEXT, "
            "PRIMARY KEY (platform, id))"
        )

    def _execute(self, sql, rows=((),)):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany(sql, rows)

    def games(self, platform_key):
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute(
                "SELECT id, name, url FROM games WHERE platform = ?",
                (platform_key,),
            ).fetchall()
        games = [{"id": i, "name": n, "url": u} for i, n, u in rows]
        return sorted(games, key=lambda game: game["name"].casefold())

    def import_page(self, platform, path):
        """Добавляет игры со страницы и возвращает их число."""
        content = Path(path).read_bytes()
        check_blocked(content)
        games = platform.parse_games(content)

        if not games:
            raise UnexpectedContentError("на странице не найдено игр")

        own = f"/consoles/{platform.key}/"
        if any(
            "/consoles/" in game["url"] and own not in game["url"]
            for game in games
        ):
            raise UnexpectedContentError("это страница другой платформы")

        self._execute(
            "INSERT OR REPLACE INTO games VALUES (?, ?, ?, ?)",
            [
                (platform.key, g["id"], g["name"], g["url"])
                for g in games
            ],
        )
        return len(games)


def move_download(source, directory):
    """Переносит скачанный браузером файл, ничего не перезаписывая."""
    source = Path(source)
    directory = Path(directory)

    if (
        source.suffix.lower() in {".part", ".crdownload"}
        or Path(f"{source}.part").exists()
        or source.stat().st_size == 0
    ):
        raise UnexpectedContentError("файл ещё не скачан до конца")

    with source.open("rb") as file:
        head = file.read(4096)
    if looks_like_html(head):
        raise UnexpectedContentError("это HTML-страница, а не игра")

    if source.parent.resolve() == directory.resolve():
        return source

    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / source.name
    number = 1
    while destination.exists():
        destination = directory / f"{source.stem}_{number}{source.suffix}"
        number += 1

    shutil.move(source, destination)
    return destination
