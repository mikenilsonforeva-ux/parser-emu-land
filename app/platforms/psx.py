import re

from bs4 import BeautifulSoup

from app.core.errors import UnexpectedContentError
from app.core.http_client import BASE_URL
from app.platforms.base import BasePlatform


class PSXPlatform(BasePlatform):
    name = "Sony PlayStation (PSX)"
    key = "psx"

    catalog_url = BASE_URL + "/consoles/psx/iso"

    def get_games(self, check_cancel=lambda: None):
        html = self.http.get_text(self.catalog_url)
        soup = BeautifulSoup(html, "html.parser")

        games = []

        for card in soup.select("div.fcontainer"):
            heading = card.select_one("h4.rheader")
            if not heading:
                continue

            name = heading.get_text(" ", strip=True)

            image = card.select_one("img[id^='pict_']")
            game_id = None

            if image:
                match = re.search(r"pict_(\d+)", image.get("id", ""))
                if match:
                    game_id = match.group(1)

            if not game_id:
                button = card.select_one(".btn-dl[onclick]")
                if button:
                    match = re.search(
                        r"getfile&id=(\d+)", button.get("onclick", "")
                    )
                    if match:
                        game_id = match.group(1)

            if not game_id:
                continue

            games.append({
                "id": game_id,
                "name": name,
                "platform": self.key,
            })

        if not games:
            raise UnexpectedContentError(
                "На странице каталога PSX не найдено ни одной игры. "
                "Возможно, изменилась разметка сайта."
            )

        return games

    def get_files(self, game):
        url = (
            self.catalog_url
            + "?act=getfile&id=" + str(game["id"])
        )

        return [{
            "name": game["name"],
            "format": "Автоматически",
            "size": "Неизвестен",
            "url": url,
            "referer": self.catalog_url,
        }]
