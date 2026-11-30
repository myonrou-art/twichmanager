# Twitch Manager

A small Windows desktop utility for signing in to **one Twitch account**, checking its OAuth authorization, and opening a Twitch channel in your normal browser.

This app does not automate playback, launch multiple viewers, or manipulate Twitch viewer counts.

## Requirements

- Windows 10/11
- Python 3.10+
- A Twitch developer application

## Configure Twitch OAuth

1. Open https://dev.twitch.tv/console/apps and create an application.
2. Set the OAuth Redirect URL to `http://localhost:8765/callback`.
3. Choose the appropriate application category (typically Website Integration).
4. Copy the Client ID and Client Secret.
5. In `app.py`, replace `PASTE_YOUR_TWITCH_CLIENT_ID_HERE` and `PASTE_YOUR_TWITCH_CLIENT_SECRET_HERE`.

Keep the Client Secret private. Do not publish a configured copy of `app.py` or commit your secret to a public repository. For a public release, use a backend OAuth flow instead of embedding a client secret in a desktop app.

## Run

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Click **Sign in with Twitch**, approve access in the browser, then click **Check authorization**. Paste a channel URL and choose **Open stream in browser**.

## Build a Windows executable

```powershell
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name TwitchManager app.py
```

The executable will be in `dist\TwitchManager.exe`.

## Security note

This starter app keeps the access token in memory only and does not ask for your Twitch password. Close the app to clear the token. Use a private developer app and never share your client secret.
