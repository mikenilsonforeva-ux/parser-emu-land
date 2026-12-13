# EmuLand Downloader

Python desktop application for browsing and downloading games from Emu-Land.net.

## Features
- PySide6 graphical interface
- HTTP client based on Requests
- Sony PlayStation (PSX) catalog parser
- Sega Mega Drive / Genesis catalog parser
- Game archive downloads

## Installation
```bash
git clone https://github.com/mikenilsonforeva-ux/parser-emu-land.git
cd parser-emu-land
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
./run.sh
```

## Project structure
- app/core/ — HTTP client
- app/gui/ — graphical interface
- app/platforms/ — platform parsers

## Tests
```bash
pip install -r requirements-dev.txt
python -m pytest
```
Tests use a local server and fake platforms; they do not contact Emu-Land.net.

## Known limitations
- Emu-Land.net uses Anubis protection against automated clients. The app
  detects the block page and reports it; it does not bypass the protection.
- The PSX and Genesis parsers have no tests against real site pages yet.
- Downloads are not yet written to `.part` files; there is no download queue
  or cancel button.

Project is under active development.
