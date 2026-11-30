# Twitch MultiView

Windows desktop app for watching up to eight Twitch channels in a 4 × 2 grid.

## Features

- Eight independent Twitch player embeds in one window.
- Each tile has its own persistent browser profile and cookie store. Use its **Login / switch account** button to sign into a different Twitch account for that tile.
- Open a channel by name or Twitch URL.
- Per-tile mute and pause/play controls.
- Streams start muted to reduce unwanted audio; use the player settings in each tile to select a lower quality when available.

The app embeds Twitch's official player and does not automate views, generate artificial viewers, or manipulate viewer counts. Watching eight active videos still requires decoding and network bandwidth; lower the quality or pause tiles to reduce resource use.

## Requirements

- Windows 10/11 (64-bit)
- Python 3.10+ for running from source

## Run locally

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## Build

On Windows:

```powershell
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name TwitchMultiView --collect-all PySide6.QtWebEngineCore --collect-all PySide6.QtWebEngineWidgets app.py
```

The executable is created at `dist\TwitchMultiView.exe`. The GitHub Actions workflow also builds a Windows executable artifact on each push to `main`.

## Profiles and privacy

Twitch cookies are stored separately for each tile in the operating system's application-data directory. Signing into a tile affects only that tile's browser profile. Do not share the Windows user profile with people you do not trust, because it contains your active web sessions.
