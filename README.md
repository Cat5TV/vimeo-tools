# 🎬 vimeo-tools

![Platform](https://img.shields.io/badge/platform-Linux-blue?logo=linux&logoColor=white)
![Python](https://img.shields.io/badge/python-3.8+-3776AB?logo=python&logoColor=white)
![Bash](https://img.shields.io/badge/shell-Bash%20%2B%20whiptail-4EAA25?logo=gnu-bash&logoColor=white)
![API](https://img.shields.io/badge/Vimeo%20API-v3.4-1AB7EA?logo=vimeo&logoColor=white)

A collection of Linux utilities built to help content creators manage large Vimeo libraries efficiently via the Vimeo REST API.

---

## 🧰 Included Tools

| Tool | Description | Interface | Status |
| :--- | :--- | :--- | :--- |
| **[Vimeo Library Privacy Guard](#-vimeo-library-privacy-guard)** | Snapshot your library's privacy baseline, bulk-lock/hide all videos, and restore them later. | `whiptail` TUI & CLI | ✅ Available |
| *More tools coming soon...* | *Planned utilities for bulk metadata, folder management, and reporting.* | — | 🚧 Planned |

---

## ⚙️ Global Setup

These prerequisites and API configuration steps apply to the tools in this repository.

### 1. Install Dependencies

<summary><strong>Debian</strong></summary>

```bash
sudo apt update && sudo apt install -y whiptail python3 python3-requests

```

<summary><strong>RHEL</strong></summary>

```bash
sudo dnf install -y newt python3 python3-requests

```

<summary><strong>Arch</strong></summary>

```bash
sudo pacman -S libnewt python python-requests

```

### 2. Configure Your Vimeo API Token

1. Go to the [Vimeo Developer Portal](https://developer.vimeo.com/apps) and create a new app (any name and description).
2. Open your app and navigate to **Authentication**.
3. Select **Authenticated (you)**, check the **`private`** and **`edit`** scopes, and click **Generate**.
4. Save the token in a locked-down `.env` file inside the tool's directory:

```bash
cat << 'EOF' > .env
VIMEO_TOKEN="paste_your_personal_access_token_here"
EOF
chmod 600 .env

```

> [!WARNING]
> Keep your `.env` file and token safe and private. Leaking this file can allow someone to compromise your Vimeo library.

---

## 🛡️ Vimeo Library Privacy Guard

A quick "kill switch" and restore utility for large Vimeo libraries. Log your current privacy settings as a baseline, bulk-switch your library to **Unlisted**, **Private**, or **Embed Only**, and restore every video to its original state whenever you're ready.

### Features

* **Baseline Snapshots:** Captures the current `privacy.view` and `privacy.embed` settings for your entire library in JSON format.
* **Password Protection Safety:** Automatically skips password-protected videos during both bulk updates and restores (since the Vimeo API cannot read or restore existing passwords) and logs them to `skipped_password_videos.log`.
* **Rate-Limit Aware:** Uses multithreading with automatic `429 Too Many Requests` backoff so large libraries complete reliably.
* **Dry-Run Mode:** Simulate bulk changes safely before touching your live library.

### Usage

#### Interactive TUI (`whiptail`)

```bash
./vimeo-guard-tui.sh

```

#### Headless CLI & Dry-Run

Load your environment variables first, then run commands directly:

```bash
source .env

# 1. Take a baseline snapshot of your current library
./vimeo_guard.py snapshot

# 2. Simulate setting all videos to private (makes zero changes)
./vimeo_guard.py set nobody --dry-run

# 3. Simulate restoring all videos back to baseline
./vimeo_guard.py restore --dry-run

```

> [!TIP]
> Remove `--dry-run` when you are ready to apply live changes. Supported privacy targets for `set` are `nobody`, `unlisted`, `anybody`, `disable`, and `contacts`.
