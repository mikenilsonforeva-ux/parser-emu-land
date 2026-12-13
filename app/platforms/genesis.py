import re
import time
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.core.errors import UnexpectedContentError
from app.core.http_client import BASE_URL
from app.platforms.base import BasePlatform


class GenesisPlatform(BasePlatform):
    name = "Sega Mega Drive / Genesis"
    key = "genesis"

    root_url = BASE_URL + "/consoles/genesis/roms"

    def _parse_games(self, html):
        soup = BeautifulSoup(html, "html.parser")
        games = []

        for card in soup.select("div.fcontainer"):
            heading = card.select_one("h4.rheader")
            image = card.select_one("img[id^='pict_']")

            if not heading or not image:
                continue

            match = re.search(r"pict_(\d+)", image.get("id", ""))
            if not match:
                continue

            link = card.select_one("a.btn-more[href]")
            if not link:
                link = card.select_one("h4 a[href]")

            games.append({
                "id": match.group(1),
                "name": heading.get_text(" ", strip=True),
                "url": urljoin(BASE_URL, link["href"]) if link else "",
                "platform": self.key,
            })

        return games

    def get_games(self, check_cancel=lambda: None):
        root_html = self.http.get_text(self.root_url)
        root = BeautifulSoup(root_html, "html.parser")

        letters = []

        for link in root.find_all("a", href=True):
            href = link["href"].rstrip("/")
            match = re.fullmatch(
                r"/consoles/genesis/roms/(0-9|[a-z])", href
            )
            if match:
                letters.append(match.group(1))

        letters = list(dict.fromkeys(letters))
        all_games = {}

        for letter in letters:
            check_cancel()
            first_url = f"{self.root_url}/{letter}/1"
            html = self.http.get_text(first_url)

            soup = BeautifulSoup(html, "html.parser")
            pages = {1}

            pattern = re.compile(
                rf"/consoles/genesis/roms/{re.escape(letter)}/(\d+)$"
            )

            for link in soup.find_all("a", href=True):
                match = pattern.search(link["href"].rstrip("/"))
                if match:
                    pages.add(int(match.group(1)))

            for page in sorted(pages):
                check_cancel()
                if page == 1:
                    page_html = html
                else:
                    page_url = f"{self.root_url}/{letter}/{page}"
                    page_html = self.http.get_text(page_url)
                    time.sleep(0.15)

                for game in self._parse_games(page_html):
                    all_games[game["id"]] = game

        if not all_games:
            raise UnexpectedContentError(
                "В каталоге Genesis не найдено ни одной игры. "
                "Возможно, изменилась разметка сайта."
            )

        return sorted(
            all_games.values(),
            key=lambda item: item["name"].casefold()
        )

    def get_files(self, game):
        url = (
            self.root_url
            + "?act=getmfl&id=" + str(game["id"])
        )

        html = self.http.get_text(
            url,
            referer=game.get("url") or self.root_url,
        )
        soup = BeautifulSoup(html, "html.parser")

        files = []

        for link in soup.select("div.file a[href]"):
            name = link.get_text(" ", strip=True)
            href = urljoin(BASE_URL, link["href"])

            parent = link.parent
            size_tag = parent.select_one("small.size")
            size = (
                size_tag.get_text(" ", strip=True)
                if size_tag else "Неизвестен"
            )

            suffix = name.rsplit(".", 1)[-1] if "." in name else "?"
            files.append({
                "name": name,
                "format": suffix.upper(),
                "size": size,
                "url": href,
                "referer": game.get("url") or self.root_url,
            })

        return files
