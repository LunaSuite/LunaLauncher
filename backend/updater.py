import json
import urllib.request
import os
import sys
import subprocess
import tempfile

URL = "https://api.github.com/repos/LunaSuite/LunaLauncher/releases/latest"

def get_release():
    request = urllib.request.Request(
        URL,
        # headers={"User-Agent": "LunaLauncher-Updater"}
    )

    with urllib.request.urlopen(request) as r:
        return json.load(r)

def check_for_updates(current_ver):
    release = get_release()

    for asset in release["assets"]:
        name = asset["name"]

        if name.endswith("-Setup.exe"):
            latest_ver = name.replace(
                "LunaLauncher-", ""
            ).replace("-Setup.exe", "")

            return latest_ver != current_ver

    return False

def get_latest_dl(OS=None):
    release = get_release()

    for asset in release["assets"]:
        if asset["name"].endswith("-Setup.exe"):
            return asset["browser_download_url"]

    return None

def launch_installer(path):
    if sys.platform == "win32":
        import ctypes
        result = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", path, None, None, 1
        )
        return result > 32

    elif sys.platform.startswith("linux"):
        subprocess.Popen(["pkexec", path])
        return True

    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
        return True

    return False

def dl_update(URL):
    temp_path = os.path.join(
        tempfile.gettempdir(),
        "LL_Update.exe"
    )

    urllib.request.urlretrieve(URL, temp_path)

    if launch_installer(temp_path):
        sys.exit()