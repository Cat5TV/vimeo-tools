#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$DIR/vimeo_guard.py"
BASELINE="$DIR/vimeo_baseline.json"
SKIPPED_LOG="$DIR/skipped_password_videos.log"
ENV_FILE="$DIR/.env"

# Load token from .env if present
if [[ -f "$ENV_FILE" ]]; then
    set -a
    # shellcheck disable=SC1090
    source "$ENV_FILE"
    set +a
fi

if [[ -z "${VIMEO_TOKEN:-}" ]]; then
    whiptail --title "Missing API Token" --msgbox \
        "VIMEO_TOKEN is not set.\n\nCreate $ENV_FILE with:\nVIMEO_TOKEN=\"your_token_here\"" 10 60
    exit 1
fi

show_skipped_if_any() {
    if [[ -s "$SKIPPED_LOG" ]]; then
        if whiptail --title "Password Videos Skipped" --yesno \
            "Some password-protected videos were skipped to preserve their passwords.\n\nView the list now?" 10 62; then
            whiptail --title "Skipped Password Videos" --scrolltext --textbox "$SKIPPED_LOG" 20 78
        fi
    fi
}

while true; do
    CHOICE=$(whiptail --title "Vimeo Library Privacy Guard" --menu "Choose an action:" 17 70 6 \
        "1" "Take New Baseline Snapshot" \
        "2" "Bulk Set: Unlisted (Hidden from public, link works)" \
        "3" "Bulk Set: Private / Nobody (Full Lockdown)" \
        "4" "Bulk Set: Embed Only / Hide from Vimeo (disable)" \
        "5" "Restore All Videos to Baseline" \
        "6" "View Last Skipped Password Videos Log" 3>&1 1>&2 2>&3) || exit 0

    case "$CHOICE" in
        1)
            "$SCRIPT" snapshot -o "$BASELINE"
            whiptail --msgbox "Baseline snapshot saved to:\n$BASELINE" 9 60
            ;;
        2|3|4)
            if [[ ! -f "$BASELINE" ]]; then
                whiptail --msgbox "No baseline found. Run option 1 (Take New Baseline Snapshot) first." 9 60
                continue
            fi
            MAP=( [2]="unlisted" [3]="nobody" [4]="disable" )
            TARGET="${MAP[$CHOICE]}"
            if whiptail --yesno "Set ALL non-password videos in baseline to '$TARGET'?" 9 60; then
                "$SCRIPT" set "$TARGET" -f "$BASELINE"
                whiptail --msgbox "Bulk update to '$TARGET' complete." 8 50
                show_skipped_if_any
            fi
            ;;
        5)
            if [[ ! -f "$BASELINE" ]]; then
                whiptail --msgbox "No baseline found. Nothing to restore." 8 50
                continue
            fi
            if whiptail --yesno "Restore ALL non-password videos back to their saved baseline?" 9 62; then
                "$SCRIPT" restore -f "$BASELINE"
                whiptail --msgbox "Restore complete." 8 45
                show_skipped_if_any
            fi
            ;;
        6)
            if [[ -s "$SKIPPED_LOG" ]]; then
                whiptail --title "Skipped Password Videos" --scrolltext --textbox "$SKIPPED_LOG" 20 78
            else
                whiptail --msgbox "No skipped password videos log found." 8 50
            fi
            ;;
    esac
done
