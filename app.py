import json
import threading
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPushButton, QPlainTextEdit, QVBoxLayout, QWidget
)

CLIENT_ID = "PASTE_YOUR_TWITCH_CLIENT_ID_HERE"
REDIRECT_URI = "http://localhost:8765/callback"
SCOPES = "user:read:email"


class CallbackHandler(BaseHTTPRequestHandler):
    result = None

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        CallbackHandler.result = {
            "code": params.get("code", [None])[0],
            "state": params.get("state", [None])[0],
            "error": params.get("error", [None])[0],
        }
        body = b"Authorization response received. You can close this tab and return to Twitch Manager."
        self.send_response(200 if CallbackHandler.result["code"] else 400)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


class TwitchManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Twitch Manager — account check")
        self.resize(760, 500)
        self.access_token = None
        self.oauth_state = None

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)

        left = QVBoxLayout()
        left.addWidget(QLabel("Twitch account"))
        self.account_label = QLabel("Not authorized")
        left.addWidget(self.account_label)
        self.login_button = QPushButton("Sign in with Twitch")
        self.login_button.clicked.connect(self.start_oauth)
        left.addWidget(self.login_button)
        self.check_button = QPushButton("Check authorization")
        self.check_button.clicked.connect(self.check_auth)
        self.check_button.setEnabled(False)
        left.addWidget(self.check_button)

        right = QVBoxLayout()
        right.addWidget(QLabel("Stream URL"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://www.twitch.tv/channel")
        right.addWidget(self.url_input)
        self.open_button = QPushButton("Open stream in browser")
        self.open_button.clicked.connect(self.open_stream)
        right.addWidget(self.open_button)

        columns = QHBoxLayout()
        columns.addLayout(left, 1)
        columns.addLayout(right, 1)
        layout.addLayout(columns)
        layout.addWidget(QLabel("Activity"))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log)

        self.log_line("Ready. Sign in using Twitch OAuth; your password is never requested or stored.")

    def log_line(self, text):
        self.log.appendPlainText(text)

    def start_oauth(self):
        if CLIENT_ID.startswith("PASTE_"):
            QMessageBox.warning(
                self, "Twitch Client ID required",
                "Create a Twitch application at dev.twitch.tv/console/apps, set OAuth Redirect URL to "
                + REDIRECT_URI + ", then paste its Client ID into CLIENT_ID at the top of app.py."
            )
            return
        self.oauth_state = __import__("secrets").token_urlsafe(24)
        CallbackHandler.result = None
        try:
            self.server = HTTPServer(("127.0.0.1", 8765), CallbackHandler)
            self.server.timeout = 120
        except OSError as exc:
            QMessageBox.critical(self, "Callback port unavailable", str(exc))
            return

        params = {
            "client_id": CLIENT_ID,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": SCOPES,
            "state": self.oauth_state,
        }
        url = "https://id.twitch.tv/oauth2/authorize?" + urllib.parse.urlencode(params)
        self.log_line("Opening Twitch authorization page…")
        webbrowser.open(url)
        threading.Thread(target=self.wait_for_callback, daemon=True).start()

    def wait_for_callback(self):
        self.server.handle_request()
        result = CallbackHandler.result
        self.server.server_close()
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, lambda: self.finish_oauth(result))

    def finish_oauth(self, result):
        if not result or result.get("state") != self.oauth_state:
            self.log_line("Authorization cancelled, timed out, or state check failed.")
            return
        if result.get("error") or not result.get("code"):
            self.log_line("Twitch authorization was not completed.")
            return
        data = urllib.parse.urlencode({
            "client_id": CLIENT_ID,
            "client_secret": self.client_secret(),
            "code": result["code"],
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
        }).encode()
        try:
            req = urllib.request.Request(
                "https://id.twitch.tv/oauth2/token", data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            with urllib.request.urlopen(req, timeout=15) as response:
                token_data = json.loads(response.read().decode())
            self.access_token = token_data["access_token"]
            self.check_auth()
        except Exception as exc:
            self.log_line("Token exchange failed: " + str(exc))

    def client_secret(self):
        return "PASTE_YOUR_TWITCH_CLIENT_SECRET_HERE"

    def check_auth(self):
        if not self.access_token:
            self.log_line("No active authorization. Sign in first.")
            return
        try:
            req = urllib.request.Request(
                "https://id.twitch.tv/oauth2/validate",
                headers={"Authorization": "OAuth " + self.access_token}
            )
            with urllib.request.urlopen(req, timeout=15) as response:
                data = json.loads(response.read().decode())
            self.account_label.setText("Authorized: " + data.get("login", "unknown"))
            self.check_button.setEnabled(True)
            self.log_line("Authorization valid for @" + data.get("login", "unknown"))
        except Exception as exc:
            self.account_label.setText("Authorization check failed")
            self.log_line("Authorization check failed: " + str(exc))

    def open_stream(self):
        url = self.url_input.text().strip()
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https") or parsed.netloc.lower() not in ("twitch.tv", "www.twitch.tv", "m.twitch.tv"):
            QMessageBox.warning(self, "Invalid URL", "Enter a Twitch channel URL, e.g. https://www.twitch.tv/channel")
            return
        if not parsed.path.strip("/"):
            QMessageBox.warning(self, "Invalid URL", "The URL must include a channel name.")
            return
        webbrowser.open(url)
        self.log_line("Opened stream in your normal browser. This app does not automate viewing or change viewer counts.")


if __name__ == "__main__":
    app = QApplication([])
    window = TwitchManager()
    window.show()
    app.exec()
