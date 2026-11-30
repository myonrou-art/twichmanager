# Twitch Manager

A small Windows desktop utility for signing in to **one Twitch account**, checking its OAuth authorization, and opening a Twitch channel in your normal browser.

It does not automate playback, launch multiple viewers, or manipulate Twitch viewer counts.

## Requirements

- Windows 10/11
- Python 3.10+
- A Twitch developer application

## Configure Twitch OAuth

1. Open https://dev.twitch.tv/console/apps and create an application.
2. Set OAuth Redirect URL to `http://localhost:8765/callback`.
3. Copy the Client ID and Client Secret; keep the secret private.
4. Replace `PASTE_YOUR_TWITCH_CLIENT_ID_HERE` in `app.py` with your Client ID.
5. Start the app and click **Sign in with Twitch**. It will ask for the Client Secret and keep it in memory only.

Do not publish your Client Secret or commit it to this repository.

## Run locally

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Sign in in your browser, approve the requested permission, then use **Check authorization**. Paste a Twitch channel URL and choose **Open stream in browser**.

## Build a Windows executable

On Windows, run:

```powershell
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name TwitchManager app.py
```

The executable will be in `dist\TwitchManager.exe`.

You can also use the **Build Windows EXE** workflow in the GitHub Actions tab. Download the `TwitchManager-Windows` artifact after the workflow finishes.

## Security and scope

The app never asks for your Twitch account password. The OAuth access token is kept in memory only and is cleared when the app closes. The Client Secret is requested at sign-in and is not saved by the app. This starter desktop flow is intended for local testing; do not distribute a desktop build with embedded developer credentials.

The app only validates the signed-in account and opens the supplied channel in the normal browser. It does not automate viewing or change Twitch viewer counts.


Build workflow trigger refresh: 2026-11-30.
