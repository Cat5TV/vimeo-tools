# vimeo-tools
Tools I've created to help me manage my Vimeo library as a content creator.

# Preinstall Dependencies

## Debian

apt install -y whiptail python3 python3-requests

## RHEL

dnf install -y newt python3 python3-requests

## Arch

pacman -S libnewt python python-requests

# Configure Your Vimeo API Token

Go to https://developer.vimeo.com/apps and create a new app (any name/description).

Open your app, go to the Authentication section and select Authenticated (you), check the private and edit checkboxes, and click Generate. That will give you your token.

Save the token in a locked-down .env file inside the folder containing vimeo-guard:

cat << 'EOF' > .env
VIMEO_TOKEN="paste_your_personal_access_token_here"
EOF
chmod 600 .env

# Run Vimeo Library Privacy Guard

## TUI

./vimeo-guard-tui.sh

## CLI / Dry Run

source .env

# 1. Take a baseline snapshot
./vimeo_guard.py snapshot

# 2. Simulate setting all videos to private (makes zero changes)
./vimeo_guard.py set nobody --dry-run

# 3. Simulate restoring from baseline
./vimeo_guard.py restore --dry-run
