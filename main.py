import json
import os
import re
import shlex
import subprocess
import sys
import uuid
import webbrowser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from tkinter import messagebox

import webview
from backend.steam import search_steam, get_game
from backend.updater import check_for_updates, get_latest_dl, dl_update

APP_NAME = "LunaLauncher"
APP_VERSION = "0.2.0"
MAX_SOURCE_SIZE = 25 * 1024 * 1024
MAX_FEATURED_SIZE = 64 * 1024
MAX_FEATURED_GAMES = 20
FEATURED_GAMES_URL = "https://raw.githubusercontent.com/LunaSuite/LunaLauncher/main/featured.txt"

def update_pass():
    if check_for_updates(APP_VERSION):
        response = messagebox.askyesno(f"{APP_NAME} - {APP_VERSION}", f"A later version of {APP_NAME} is available, do you wish to install it?")
        if response:
            download_url = get_latest_dl()

            if download_url:
                dl_update(download_url)
        else:
            return
    else:
        return

def get_data_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home())
        directory = Path(base) / APP_NAME
    elif sys.platform == "darwin":
        directory = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
        directory = Path(base) / APP_NAME

    directory.mkdir(parents=True, exist_ok=True)
    return directory


DATA_DIR = get_data_dir()
SOURCES_FILE = DATA_DIR / "sources.json"
GAMES_FILE = DATA_DIR / "games.json"


def load_registry():
    if not SOURCES_FILE.exists():
        return []

    try:
        with SOURCES_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_registry(sources):
    temporary_file = SOURCES_FILE.with_suffix(".tmp")
    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(sources, file, indent=4, ensure_ascii=False)
    temporary_file.replace(SOURCES_FILE)


def load_games():
    if not GAMES_FILE.exists():
        return []

    try:
        with GAMES_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_games(games):
    temporary_file = GAMES_FILE.with_suffix(".tmp")
    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(games, file, indent=4, ensure_ascii=False)
    temporary_file.replace(GAMES_FILE)


def validate_source_url(url):
    parsed = urlparse(str(url).strip())
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Remote sources must use a valid HTTPS URL.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing embedded credentials are not allowed.")
    return parsed.geturl()


def read_remote_json(url):
    url = validate_source_url(url)
    request = Request(
        url,
        headers={
            "User-Agent": "LunaLauncher/0.1.0",
            "Accept": "application/json"
        }
    )

    try:
        with urlopen(request, timeout=15) as response:
            final_url = validate_source_url(response.geturl())
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > MAX_SOURCE_SIZE:
                raise ValueError("The source file is larger than 25 MB.")
            content = response.read(MAX_SOURCE_SIZE + 1)
    except HTTPError as error:
        raise ValueError(f"The server returned HTTP {error.code}.") from error
    except URLError as error:
        raise ValueError(f"Could not reach the source: {error.reason}") from error
    except TimeoutError as error:
        raise ValueError("The source request timed out.") from error

    if len(content) > MAX_SOURCE_SIZE:
        raise ValueError("The source file is larger than 25 MB.")

    try:
        return json.loads(content.decode("utf-8-sig")), final_url
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("The source does not contain valid UTF-8 JSON.") from error


def read_local_json(path):
    source_path = Path(path).expanduser().resolve()
    if not source_path.is_file() or source_path.suffix.lower() != ".json":
        raise ValueError("Please select an existing .json file.")
    if source_path.stat().st_size > MAX_SOURCE_SIZE:
        raise ValueError("The source file is larger than 25 MB.")

    try:
        with source_path.open("r", encoding="utf-8-sig") as file:
            return json.load(file), str(source_path)
    except json.JSONDecodeError as error:
        raise ValueError("The selected file does not contain valid JSON.") from error
    except UnicodeDecodeError as error:
        raise ValueError("The selected file is not valid UTF-8.") from error


def normalize_source(data):
    if not isinstance(data, dict):
        raise ValueError("The source JSON must contain an object at its root.")

    name = data.get("name")
    downloads = data.get("downloads")

    if not isinstance(name, str) or not name.strip():
        raise ValueError('The source must have a non-empty "name" field.')
    if not isinstance(downloads, list):
        raise ValueError('The source must contain a "downloads" array.')

    normalized_downloads = []
    for item in downloads:
        if not isinstance(item, dict):
            continue

        title = item.get("title")
        uris = item.get("uris", [])
        if not isinstance(title, str) or not title.strip():
            continue
        if not isinstance(uris, list):
            uris = []

        safe_uris = []
        for uri in uris:
            if not isinstance(uri, str):
                continue
            uri = uri.strip()
            scheme = urlparse(uri).scheme.lower()
            if scheme in {"https", "http", "magnet"}:
                safe_uris.append(uri)

        normalized_downloads.append({
            "title": title.strip(),
            "uris": safe_uris,
            "uploadDate": str(item.get("uploadDate") or ""),
            "fileSize": str(item.get("fileSize") or "Unknown size")
        })

    return {
        "name": name.strip(),
        "downloads": normalized_downloads
    }


class Api:
    def __init__(self):
        self.sources = load_registry()
        self.game_cache = {}
        self.games = []

        saved_games = load_games()
        for item in saved_games:
            if not isinstance(item, dict):
                continue

            name = str(item.get("name") or "").strip()
            appid = str(item.get("appid") or "").strip()
            executable = str(item.get("executable") or "").strip()
            if not executable:
                continue

            if not name and appid.isdigit():
                try:
                    steam_game = get_game(int(appid))
                    name = str(steam_game.get("name") or "").strip() if steam_game else ""
                except Exception:
                    name = ""

                if not name:
                    name = f"App {appid}"

            if not name:
                continue

            arguments = str(item.get("arguments") or "").strip() or None
            artwork = item.get("artwork")
            if not isinstance(artwork, dict):
                artwork = {}

            self.games.append({
                "name": name,
                "executable": executable,
                "arguments": arguments,
                "artwork": artwork
            })

        if self.games != saved_games:
            save_games(self.games)

    def get_version(self):
        return APP_VERSION

    def getMyGames(self):
        return self.games

    def selectExecutable(self):
        try:
            if not webview.windows:
                raise ValueError("The application window is not ready.")

            selection = webview.windows[0].create_file_dialog(
                webview.FileDialog.OPEN,
                allow_multiple=False,
                file_types=("Executable files (*.exe)", "All files (*.*)")
            )
            if not selection:
                return {"success": False, "cancelled": True, "message": "Selection cancelled."}

            path = selection[0] if isinstance(selection, (list, tuple)) else selection
            print(f"PATH : {str(Path(path).resolve())}")
            return {"success": True, "path": str(Path(path).resolve())}
        except Exception as error:
            return {"success": False, "message": str(error)}

    # def saveGame(
    #     self,
    #     name: str,
    #     executable: str,
    #     arguments: str | None = None,
    #     artwork: dict | None = None
    # ):
    def saveGame(self, data):
        name = data.get("name")
        executable = data.get("executable")
        arguments = data.get("arguments") or None
        artwork = data.get("artwork") or {}
        print("saveGame arguments:", repr(name), repr(executable), repr(arguments), repr(artwork))
        try:
            name = str(name or "").strip()
            executable_value = str(executable or "").strip()
            if len(executable_value) >= 2 and executable_value[0] == executable_value[-1] == '"':
                executable_value = executable_value[1:-1]

            executable_path = Path(executable_value).expanduser()
            print(executable_path)
            arguments = str(arguments or "").strip() or None

            if not name:
                raise ValueError("Game name is missing.")
            if not executable_path.is_file():
                print("FILE :", executable_path)
                raise ValueError("Select an existing executable file.")

            artwork = artwork if isinstance(artwork, dict) else {}
            artwork = {
                key: value
                for key, value in artwork.items()
                if key in {
                    "icon",
                    "capsule",
                    "header",
                    "background",
                    "background_raw",
                    "library_hero",
                    "library_capsule",
                    "logo"
                }
                and isinstance(value, str)
                and value.startswith("https://")
            }

            entry = {
                "name": name,
                "executable": str(executable_path.resolve()),
                "arguments": arguments,
                "artwork": artwork
            }

            existing = next(
                (game for game in self.games if game["name"].casefold() == name.casefold()),
                None
            )
            if existing:
                existing.update(entry)
            else:
                self.games.append(entry)

            save_games(self.games)
            return {"success": True, "message": "Game saved to My Games."}
        except Exception as error:
            print(error)
            return {"success": False, "message": str(error)}

    def removeGame(self, name: str):
        name = str(name or "").strip()
        original_count = len(self.games)
        self.games = [
            game for game in self.games
            if game.get("name", "").casefold() != name.casefold()
        ]

        if len(self.games) == original_count:
            return {"success": False, "message": "Game not found."}

        save_games(self.games)
        return {"success": True, "message": "Game removed from My Games."}

    def launchGame(self, name: str):
        name = str(name or "").strip()
        game = next(
            (item for item in self.games if item.get("name", "").casefold() == name.casefold()),
            None
        )
        if not game:
            return {"success": False, "message": "Game not found in My Games."}

        executable = Path(game.get("executable", "")).expanduser()
        if not executable.is_file():
            return {"success": False, "message": "The configured executable no longer exists."}

        try:
            arguments = shlex.split(game.get("arguments") or "", posix=True)
            subprocess.Popen(
                [str(executable), *arguments],
                cwd=str(executable.parent),
                shell=False
            )
            return {"success": True, "message": f"Launching {name}."}
        except (OSError, ValueError) as error:
            return {"success": False, "message": f"Could not launch the game: {error}"}

    @staticmethod
    def _format_game(appid, game):
        return {
            "strings": {
                "appid": appid,
                "description": game.get("short_description"),
                "description_full": game.get("detailed_description"),
                "developers": game.get("developers", []),
                "publishers": game.get("publishers", []),
                "release_date": game.get("release_date", {}).get("date"),
                "genres": [genre.get("description") for genre in game.get("genres", [])],
                "categories": [category.get("description") for category in game.get("categories", [])],
                "website": game.get("website"),
                "platforms": game.get("platforms", {})
            },
            "imgs": {
                "screenshots": [shot.get("path_full") for shot in game.get("screenshots", [])],
                "trailers": [
                    movie.get("webm", {}).get("max") or movie.get("mp4", {}).get("max")
                    for movie in game.get("movies", [])
                ]
            },
            "grids": {
                "icon": game.get("capsule_image"),
                "header": game.get("header_image"),
                "capsule": game.get("capsule_image"),
                "background": game.get("background"),
                "background_raw": game.get("background_raw"),
                "library_hero": game.get("library_hero"),
                "library_capsule": game.get("library_capsule"),
                "logo": game.get("logo")
            }
        }

    def getFeaturedGames(self):
        request = Request(
            FEATURED_GAMES_URL,
            headers={
                "User-Agent": "LunaLauncher/0.1.0",
                "Accept": "text/plain"
            }
        )

        try:
            with urlopen(request, timeout=15) as response:
                validate_source_url(response.geturl())
                content_length = response.headers.get("Content-Length")
                if content_length and int(content_length) > MAX_FEATURED_SIZE:
                    raise ValueError("The featured list is larger than 64 KB.")
                content = response.read(MAX_FEATURED_SIZE + 1)
        except HTTPError as error:
            return {"success": False, "message": f"Featured list returned HTTP {error.code}.", "games": []}
        except URLError as error:
            return {"success": False, "message": f"Could not reach the featured list: {error.reason}", "games": []}
        except TimeoutError:
            return {"success": False, "message": "The featured list request timed out.", "games": []}
        except ValueError as error:
            return {"success": False, "message": str(error), "games": []}

        if len(content) > MAX_FEATURED_SIZE:
            return {"success": False, "message": "The featured list is larger than 64 KB.", "games": []}

        try:
            lines = content.decode("utf-8-sig").splitlines()
        except UnicodeDecodeError:
            return {"success": False, "message": "The featured list must use UTF-8 encoding.", "games": []}

        appids = []
        seen = set()

        for line in lines:
            appid = line.split("#", 1)[0].strip()
            if not appid or not appid.isdecimal() or appid in seen:
                continue

            seen.add(appid)
            appids.append(appid)

            if len(appids) >= MAX_FEATURED_GAMES:
                break

        featured_games = []

        for appid in appids:
            try:
                game = self.game_cache.get(appid)
                if game is None:
                    game = get_game(int(appid))

                if not game:
                    continue

                self.game_cache[appid] = game
                name = str(game.get("name") or f"App {appid}").strip()
                featured_games.append({
                    "name": name,
                    "game": self._format_game(appid, game)
                })
            except Exception:
                continue

        return {
            "success": True,
            "message": "",
            "games": featured_games
        }

    def getStrings(self, name: str):
        if not name:
            return {}

        results = search_steam(str(name))
        output = {}

        for result in results[:5]:
            appid = result.get("id")
            game_name = result.get("name")
            if not appid or not game_name:
                continue

            game = get_game(appid)
            if not game:
                continue

            appid = str(appid)
            self.game_cache[appid] = game
            output[game_name] = self._format_game(appid, game)

        return output

    def _find_duplicate(self, source_type, location):
        normalized = str(location).casefold()
        return next((source for source in self.sources
                     if source.get("type") == source_type
                     and str(source.get("location", "")).casefold() == normalized), None)

    def _register_source(self, source_type, location, data):
        normalized = normalize_source(data)
        duplicate = self._find_duplicate(source_type, location)

        if duplicate:
            duplicate["name"] = normalized["name"]
            duplicate["downloads"] = normalized["downloads"]
            duplicate["lastError"] = ""
            save_registry(self.sources)
            return {"success": True, "message": "Source updated.", "source": self._public_source(duplicate)}

        source = {
            "id": uuid.uuid4().hex,
            "type": source_type,
            "location": str(location),
            "name": normalized["name"],
            "downloads": normalized["downloads"],
            "lastError": ""
        }
        self.sources.append(source)
        save_registry(self.sources)
        return {"success": True, "message": "Source added.", "source": self._public_source(source)}

    @staticmethod
    def _public_source(source):
        return {
            "id": source.get("id"),
            "type": source.get("type"),
            "location": source.get("location"),
            "name": source.get("name"),
            "downloads": source.get("downloads", []),
            "lastError": source.get("lastError", "")
        }

    def getSources(self):
        return [self._public_source(source) for source in self.sources]

    def addLocalSource(self):
        try:
            windows = webview.windows
            if not windows:
                raise ValueError("The application window is not ready.")
            selection = windows[0].create_file_dialog(
                webview.FileDialog.OPEN,
                allow_multiple=False,
                file_types=("JSON files (*.json)",)
            )
            if not selection:
                return {"success": False, "cancelled": True, "message": "Import cancelled."}

            path = selection[0] if isinstance(selection, (list, tuple)) else selection
            data, resolved_path = read_local_json(path)
            return self._register_source("local", resolved_path, data)
        except Exception as error:
            return {"success": False, "message": str(error)}

    def addRemoteSource(self, url: str):
        try:
            data, final_url = read_remote_json(url)
            return self._register_source("remote", final_url, data)
        except Exception as error:
            return {"success": False, "message": str(error)}

    def refreshSource(self, source_id: str):
        source = next((item for item in self.sources if item.get("id") == source_id), None)
        if not source:
            return {"success": False, "message": "Source not found."}

        try:
            if source.get("type") == "remote":
                data, final_url = read_remote_json(source.get("location", ""))
                source["location"] = final_url
            else:
                data, _ = read_local_json(source.get("location", ""))

            normalized = normalize_source(data)
            source["name"] = normalized["name"]
            source["downloads"] = normalized["downloads"]
            source["lastError"] = ""
            save_registry(self.sources)
            return {"success": True, "message": "Source refreshed.", "source": self._public_source(source)}
        except Exception as error:
            source["lastError"] = str(error)
            save_registry(self.sources)
            return {"success": False, "message": str(error)}

    def removeSource(self, source_id: str):
        original_count = len(self.sources)
        self.sources = [source for source in self.sources if source.get("id") != source_id]
        if len(self.sources) == original_count:
            return {"success": False, "message": "Source not found."}
        save_registry(self.sources)
        return {"success": True, "message": "Source removed."}

    def minimize(self):
        if webview.windows:
            webview.windows[0].minimize()
        return True

    def close(self):
        if webview.windows:
            webview.windows[0].destroy()
        return True
    
    def sfs(self):
        if webview.windows:
            webview.windows[0].toggle_fullscreen()
            # time.sleep(.5)
        return True

    def openDownloadUri(self, uri: str):
        if not isinstance(uri, str):
            return {"success": False, "message": "Invalid download link."}

        uri = uri.strip()
        scheme = urlparse(uri).scheme.lower()
        if scheme not in {"https", "http", "magnet"}:
            return {"success": False, "message": "This link type is not supported."}

        try:
            opened = webbrowser.open(uri)
            if not opened:
                return {"success": False, "message": "Windows could not open this link. Check your default browser or torrent client."}
            return {"success": True, "message": "Link opened in the configured application."}
        except Exception as error:
            return {"success": False, "message": str(error)}

if __name__ == "__main__":
    update_pass()
    api = Api()
    window = webview.create_window(
        f"{APP_NAME} - v{APP_VERSION}",
        str(Path(__file__).parent / "frontend" / "index.html"),
        js_api=api,
        min_size=(900, 600),
        width=1100,
        height=700,
        frameless=True,
        easy_drag=False,
        resizable=True,
        shadow=True
    )
    webview.start()