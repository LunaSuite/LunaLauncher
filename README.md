<!--
  LunaLauncher — README
  Screenshots can be added under docs/screenshots/ when captured from the actual app.
-->

<div align="center">

# 🌙 LunaLauncher

### Your games. Your library. Your way.

A free, privacy-focused desktop game launcher built to keep your game collection organised — without forcing you into another account, ad-filled client, or noisy ecosystem.

<br>

[![Latest Release](https://img.shields.io/github/v/release/LunaSuite/LunaLauncher?style=for-the-badge&logo=github&color=8b5cf6)](https://github.com/LunaSuite/LunaLauncher/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/LunaSuite/LunaLauncher/total?style=for-the-badge&logo=github&color=6366f1)](https://github.com/LunaSuite/LunaLauncher/releases)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows)](https://github.com/LunaSuite/LunaLauncher/releases/latest)
[![Issues](https://img.shields.io/github/issues/LunaSuite/LunaLauncher?style=for-the-badge&logo=github)](https://github.com/LunaSuite/LunaLauncher/issues)

<br>

![LunaLauncher Home Page](https://launcher.lunasuite.top/screenshot.png)

<br>

**[⬇ Download LunaLauncher](https://github.com/LunaSuite/LunaLauncher/releases/latest)** · **[🌐 Project website](https://launcher.lunasuite.top/)** · **[💬 Report a bug](https://github.com/LunaSuite/LunaLauncher/issues)**

</div>

---

## ✨ What is LunaLauncher?

LunaLauncher is a lightweight desktop launcher designed around one simple idea: **your game library should belong to you.**

Add games installed on your computer, browse Steam game information, organise your collection, and manage custom download sources — all from one desktop interface.

No account is required to use the launcher. No advertisements or built-in usage-tracking system are part of the application.

## 🚀 Features

| Feature | What it does |
| --- | --- |
| 🎮 **My Games** | Add your own games by selecting their executable, give them a name, and launch them directly. |
| 🖼️ **Game artwork** | Keep artwork metadata with your library entries, including icons, headers, backgrounds, capsules and logos. |
| 🔎 **Steam search** | Search for games and retrieve descriptions, developers, publishers, release dates, genres, categories, screenshots, trailers and artwork through Steam's public Store endpoints. |
| ⭐ **Featured games** | Discover a curated selection of games provided by the project. |
| 📦 **Custom sources** | Import download catalogues from local JSON files or remote HTTPS URLs. |
| 🔄 **Source management** | Refresh, update and remove registered sources. |
| 🔗 **Flexible download links** | Open supported HTTP, HTTPS and magnet links with the application configured on your system. |
| ♻️ **Update checks** | Check GitHub Releases for a newer installer and offer to download it. |
| 💾 **Local storage** | Keep your game library and source registry in your user configuration directory. |

## 🖥️ Screenshots

> Screenshots of the actual desktop application will be added here. The repository currently does not include screenshot assets, and we would rather show real captures than mockups.

<!--
  Suggested layout once real captures are committed:
  ![LunaLauncher — My Games](docs/screenshots/my-games.png)
  ![LunaLauncher — Game details](docs/screenshots/game-details.png)
  ![LunaLauncher — Sources](docs/screenshots/sources.png)
-->

## 📥 Download & install

1. Open the **[latest LunaLauncher release](https://github.com/LunaSuite/LunaLauncher/releases/latest)**.
2. Download the `LunaLauncher-<version>-Setup.exe` installer.
3. Run the installer and follow its instructions.
4. Launch LunaLauncher and start building your library.

> **Note:** The published installer is currently a Windows `.exe` package. Check the release notes for the exact version and available assets.

## 🧩 Custom download sources

LunaLauncher can load catalogues from local JSON files or remote HTTPS endpoints.

A source JSON document uses this general structure:

```json
{
  "name": "Example source",
  "downloads": [
    {
      "title": "Example download",
      "uris": [
        "https://example.com/download",
        "magnet:?xt=urn:btih:..."
      ],
      "uploadDate": "2026-01-01",
      "fileSize": "1.2 GB"
    }
  ]
}
```

Each download entry contains a title and a list of supported links. The date and file size are optional descriptive values.

**Remote sources must use HTTPS.** LunaLauncher validates the source format, limits the size of imported JSON files, and accepts HTTP, HTTPS and magnet links as download targets.

Only add sources you trust. LunaLauncher does not verify the legitimacy or safety of third-party files.

## 🛠️ Built with

- **Python** — application logic and local data management.
- **pywebview** — desktop window and Python-to-JavaScript bridge.
- **Requests** — Steam Store API requests.
- **Steam Store endpoints** — game metadata and artwork.
- **GitHub Releases** — application update discovery and installer downloads.

## 🧑‍💻 Development

Want to explore the code or contribute?

### Requirements

- Python 3
- The Python packages used by the project:
  - `pywebview`
  - `requests`

### Run from source

Clone the repository:

```bash
git clone https://github.com/LunaSuite/LunaLauncher.git
cd LunaLauncher
```

Install the dependencies:

```bash
python -m pip install pywebview requests
```

Start the application:

```bash
python main.py
```

The current application entry point loads its interface from the configured web frontend and communicates with it through the pywebview JavaScript API.

### Project structure

```text
LunaLauncher/
├── backend/
│   ├── steam.py       # Steam game search and metadata
│   └── updater.py     # GitHub release update checks
├── main.py            # Application logic and desktop entry point
├── featured.txt       # Curated featured Steam App IDs
└── LICENSE            # GNU GPL v3
```

## 🔐 Privacy & network usage

LunaLauncher is designed to avoid unnecessary account requirements and built-in tracking.

A few features do require an internet connection:

- Steam search and game metadata use Steam's public Store endpoints.
- Featured games are loaded from this repository.
- Update checks query GitHub Releases.
- Remote sources are fetched from the HTTPS URLs you add.

Your game list and registered source list are stored locally in your operating system's user configuration directory.

## 🤝 Contributing

Contributions, bug reports and ideas are welcome!

1. Check the existing [issues](https://github.com/LunaSuite/LunaLauncher/issues) before opening a new one.
2. Fork the repository.
3. Create a branch for your changes.
4. Keep pull requests focused and explain what changed.
5. Open a pull request with a clear description.

For bugs, include your operating system, LunaLauncher version, steps to reproduce the issue and relevant logs — but never include private information.

## 📜 License

LunaLauncher is distributed under the **GNU General Public License v3.0**. See the [LICENSE](LICENSE) file for the complete license text.

---

<div align="center">

Made with 🌙 by **[LunaSuite](https://github.com/LunaSuite)**

<sub>If LunaLauncher looks interesting, consider giving the repository a ⭐ — it helps the project get discovered.</sub>

</div>
