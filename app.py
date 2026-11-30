import json
import secrets
import threading
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPushButton, QPlainTextEdit, QVBoxLayout, QWidget,
    QInputDialog
)

CLIENT_ID = ""
REDIRECT_URI = "http://localhost:8765/callback"
SCOPES = "user:read:email"


class CallbackHandler(BaseHTTPRequestHandler):
    result = None

    def do_GET(self):
        params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        CallbackHandler.result = {
            "code": params.get("code", [None])[0],
            "state": params.get("state", [None])[0],
            "error": params.get("error", [None])[0],
        }
        body = b"Authorization response received. Return to Twitch Manager."
        self.send_response(200 if CallbackHandler.result["code"] else 400)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


class TwitchManager(QMainWindow):
    oauth_result = Signal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Twitch Manager")
        self.resize(760, 500)
        self.access_token = None
        self.oauth_state = None
        self.client_secret = None
        self.oauth_result.connect(self.finish_oauth)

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
        self.log_line("Ready. Twitch password is never requested or stored.")

    def log_line(self, message):
        self.log.appendPlainText(message)

    def start_oauth(self):
        if not CLIENT_ID and not hasattr(self, "client_id"):
            QMessageBox.warning(
                self, "Client ID required",
                "Create an app at dev.twitch.tv/console/apps. Set OAuth Redirect URL to "
                + REDIRECT_URI + ", then paste its Client ID into CLIENT_ID in app.py."
            )
            return

        client_id, accepted = QInputDialog.getText(
            self, "Twitch Client ID", "Enter your Twitch Client ID:"
        )
        if not accepted or not client_id.strip():
            return
        self.client_id = client_id.strip()
        secret, accepted = QInputDialog.getText(
            self, "Twitch Client Secret",
            "Enter your Twitch Client Secret (kept in memory only):"
        )
        if not accepted or not secret.strip():
            return
        self.client_secret = secret.strip()
        self.oauth_state = secrets.token_urlsafe(24)
        CallbackHandler.result = None

        try:
            self.server = HTTPServer(("127.0.0.1", 8765), CallbackHandler)
            self.server.timeout = 120
        except OSError as exc:
            QMessageBox.critical(self, "Callback port unavailable", str(exc))
            return

        params = {
            "client_id": self.client_id,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": SCOPES,
            "state": self.oauth_state,
        }
        webbrowser.open("https://id.twitch.tv/oauth2/authorize?" + urllib.parse.urlencode(params))
        self.log_line("Waiting for Twitch authorization in your browser…")
        threading.Thread(target=self.wait_for_callback, daemon=True).start()

    def wait_for_callback(self):
        self.server.handle_request()
        result = CallbackHandler.result
        self.server.server_close()
        self.oauth_result.emit(result)

    def finish_oauth(self, result):
        if not result or result.get("state") != self.oauth_state:
            self.log_line("Authorization cancelled, timed out, or state check failed.")
            return
        if result.get("error") or not result.get("code"):
            self.log_line("Twitch authorization was not completed.")
            return
        body = urllib.parse.urlencode({
            "client_id": CLIENT_ID,
            "client_secret": self.client_secret,
            "code": result["code"],
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
        }).encode()
        try:
            req = urllib.request.Request(
                "https://id.twitch.tv/oauth2/token", data=body,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            with urllib.request.urlopen(req, timeout=15) as response:
                token_data = json.loads(response.read().decode())
            self.access_token = token_data["access_token"]
            self.check_auth()
        except Exception as exc:
            self.log_line("Token exchange failed: " + str(exc))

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
            login = data.get("login", "unknown")
            self.account_label.setText("Authorized: @" + login)
            self.check_button.setEnabled(True)
            self.log_line("Authorization valid for @" + login)
        except Exception as exc:
            self.account_label.setText("Authorization check failed")
            self.log_line("Authorization check failed: " + str(exc))

    def open_stream(self):
        url = self.url_input.text().strip()
        parsed = urllib.parse.urlparse(url)
        allowed_hosts = ("twitch.tv", "www.twitch.tv", "m.twitch.tv")
        if parsed.scheme not in ("http", "https") or parsed.netloc.lower() not in allowed_hosts:
            QMessageBox.warning(self, "Invalid URL", "Enter a Twitch channel URL, e.g. https://www.twitch.tv/channel")
            return
        if not parsed.path.strip("/"):
            QMessageBox.warning(self, "Invalid URL", "The URL must include a channel name.")
            return
        webbrowser.open(url)
        self.log_line("Opened the channel in your normal browser. No automated viewing or viewer-count manipulation.")


if __name__ == "__main__":
    app = QApplication([])
    window = TwitchManager()
    window.show()
    app.exec()
