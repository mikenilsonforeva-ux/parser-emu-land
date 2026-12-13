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

Project is under active development.
