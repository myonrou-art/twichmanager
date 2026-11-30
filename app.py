import html
import os
import re
import sys
from urllib.parse import urlparse

from PySide6.QtCore import QStandardPaths, QUrl
from PySide6.QtWidgets import (
    QApplication, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView


APP_NAME = "Twitch MultiView"
SLOT_COUNT = 8
PARENT_HOST = "localhost"


def channel_from_url(value: str):
    value = value.strip()
    if not value:
        return None
    if "://" not in value:
        value = "https://www.twitch.tv/" + value.lstrip("@/")
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        return None
    if parsed.hostname not in ("twitch.tv", "www.twitch.tv", "m.twitch.tv"):
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if not parts:
        return None
    channel = parts[0]
    if not re.fullmatch(r"[A-Za-z0-9_]{1,25}", channel):
        return None
    reserved = {"directory", "downloads", "jobs", "login", "signup", "settings", "p"}
    if channel.lower() in reserved:
        return None
    return channel


class StreamTile(QWidget):
    def __init__(self, number: int, data_root: str, parent=None):
        super().__init__(parent)
        self.number = number
        self.channel = None
        self.muted = True
        self.playing = False

        self.profile = QWebEngineProfile(f"multiview_slot_{number}", self)
        profile_dir = os.path.join(data_root, "profiles", f"slot_{number}")
        os.makedirs(profile_dir, exist_ok=True)
        self.profile.setPersistentStoragePath(profile_dir)
        self.profile.setCachePath(os.path.join(profile_dir, "cache"))
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
        )

        outer = QVBoxLayout(self)
        outer.setContentsMargins(5, 5, 5, 5)
        outer.setSpacing(4)

        top = QHBoxLayout()
        top.addWidget(QLabel(f"#{number}"))
        self.url = QLineEdit()
        self.url.setPlaceholderText("Twitch channel URL or channel name")
        top.addWidget(self.url, 1)
        self.open_button = QPushButton("Open")
        self.open_button.clicked.connect(self.open_stream)
        top.addWidget(self.open_button)
        outer.addLayout(top)

        self.view = QWebEngineView(self)
        self.view.setPage(QWebEnginePage(self.profile, self.view))
        self.view.setMinimumHeight(155)
        outer.addWidget(self.view, 1)

        controls = QHBoxLayout()
        self.login_button = QPushButton("Login / switch account")
        self.login_button.clicked.connect(self.open_login)
        controls.addWidget(self.login_button)
        self.return_button = QPushButton("Back to stream")
        self.return_button.clicked.connect(self.load_player)
        controls.addWidget(self.return_button)
        self.sound_button = QPushButton("Unmute")
        self.sound_button.clicked.connect(self.toggle_mute)
        controls.addWidget(self.sound_button)
        self.pause_button = QPushButton("Pause")
        self.pause_button.clicked.connect(self.toggle_pause)
        controls.addWidget(self.pause_button)
        outer.addLayout(controls)

        self.view.setHtml(
            "<html><body style='margin:0;background:#111;color:#aaa;"
            "font:14px sans-serif;display:grid;place-items:center'>"
            "<div>Enter a Twitch channel above and press Open.</div></body></html>"
        )

    def open_stream(self):
        channel = channel_from_url(self.url.text())
        if not channel:
            QMessageBox.warning(
                self, "Invalid Twitch channel",
                "Enter a channel name or URL such as https://www.twitch.tv/channelname."
            )
            return
        self.channel = channel
        self.muted = True
        self.playing = True
        self.sound_button.setText("Unmute")
        self.pause_button.setText("Pause")
        self.load_player()

    def load_player(self):
        if not self.channel:
            return
        channel = html.escape(self.channel, quote=True)
        muted = "true" if self.muted else "false"
        autoplay = "true" if self.playing else "false"
        player_url = (
            "https://player.twitch.tv/?channel=" + channel
            + "&parent=" + PARENT_HOST
            + "&autoplay=" + autoplay
            + "&muted=" + muted
            + "&controls=true"
        )
        page = (
            "<!doctype html><html><head><meta name='viewport' "
            "content='width=device-width,initial-scale=1'></head>"
            "<body style='margin:0;background:#000;overflow:hidden'>"
            "<iframe src='" + player_url + "' width='100%' height='100%' "
            "allowfullscreen='true' scrolling='no' frameborder='0' "
            "allow='autoplay; fullscreen'></iframe></body></html>"
        )
        self.view.setHtml(page, QUrl("http://" + PARENT_HOST + "/"))

    def open_login(self):
        self.view.setUrl(QUrl("https://www.twitch.tv/login"))

    def toggle_mute(self):
        self.muted = not self.muted
        self.sound_button.setText("Unmute" if self.muted else "Mute")
        # Reloading the embedded player applies the mute setting reliably.
        self.load_player()

    def toggle_pause(self):
        self.playing = not self.playing
        self.pause_button.setText("Pause" if self.playing else "Play")
        self.load_player()


class MultiViewWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Twitch MultiView — 8 streams")
        self.resize(1600, 1000)
        data_root = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppDataLocation
        )
        os.makedirs(data_root, exist_ok=True)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        heading = QHBoxLayout()
        title = QLabel("TWITCH MULTIVIEW")
        title.setStyleSheet("font-size:20px;font-weight:700;color:#9147ff")
        heading.addWidget(title)
        heading.addStretch(1)
        heading.addWidget(QLabel("8 independent slots · isolated browser profiles"))
        root.addLayout(heading)

        note = QLabel(
            "Each slot keeps its own Twitch cookies and login. Streams start muted. "
            "Eight active videos still use CPU/GPU and network bandwidth."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color:#aaa;padding:4px")
        root.addWidget(note)

        grid = QGridLayout()
        grid.setSpacing(6)
        root.addLayout(grid, 1)
        self.tiles = []
        for index in range(SLOT_COUNT):
            tile = StreamTile(index + 1, data_root, self)
            tile.setStyleSheet(
                "QWidget{background:#18181b;color:#efeff1;border:1px solid #34343b;"
                "border-radius:5px} QLineEdit{background:#0e0e10;padding:5px;"
                "border:1px solid #555;border-radius:3px} QPushButton{padding:5px;"
                "background:#303038;border:0;border-radius:3px}"
                "QPushButton:hover{background:#9147ff}"
            )
            grid.addWidget(tile, index // 4, index % 4)
            self.tiles.append(tile)

        footer = QLabel(
            "Tip: use the Twitch player settings inside each tile to lower video quality. "
            "Use separate Login / switch account buttons to sign into different accounts."
        )
        footer.setWordWrap(True)
        footer.setStyleSheet("color:#aaa;padding:4px")
        root.addWidget(footer)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = MultiViewWindow()
    window.show()
    sys.exit(app.exec())
