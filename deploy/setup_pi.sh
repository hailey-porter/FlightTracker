#!/usr/bin/env bash
# One-shot Raspberry Pi setup for FlightTracker:
#   1. Installs a Python venv with the app's dependencies
#   2. Installs + enables a systemd service (start on boot, restart on crash)
#   3. Sets up Chromium kiosk mode so the attached screen shows the dashboard
#      automatically on boot
#
# Usage: run from a checkout of this repo on the Pi, as a normal sudo-capable
# user (do NOT run as root):
#
#     bash deploy/setup_pi.sh
#
# After it finishes the Pi will serve the dashboard at http://127.0.0.1:5000
# and show it full-screen on the attached display. Reboot to verify.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVICE_USER="${SUDO_USER:-$USER}"
SERVICE_HOME="$(getent passwd "$SERVICE_USER" | cut -d: -f6)"
APP_URL="http://127.0.0.1:5000"

if [ "$(id -u)" -eq 0 ]; then
    echo "error: run this script as a normal user, not root (it calls sudo itself)" >&2
    exit 1
fi

echo "==> FlightTracker setup"
echo "    repo:  $REPO_DIR"
echo "    user:  $SERVICE_USER"

if ! grep -qi raspberry /proc/cpuinfo 2>/dev/null \
    && ! grep -qi raspberry /sys/firmware/devicetree/base/model 2>/dev/null; then
    echo "warning: this does not look like a Raspberry Pi; continuing anyway" >&2
fi

# --- 1. System packages ----------------------------------------------------
echo "==> Installing system packages"
sudo apt-get update
sudo apt-get install -y python3-venv python3-full curl
# Debian/Raspberry Pi OS ships 'chromium'; some images alias it as
# 'chromium-browser'. Try both.
sudo apt-get install -y chromium \
    || sudo apt-get install -y chromium-browser

# --- 2. Python venv + dependencies -----------------------------------------
echo "==> Creating Python venv and installing dependencies"
if [ ! -x "$REPO_DIR/.venv/bin/python" ]; then
    sudo -u "$SERVICE_USER" python3 -m venv "$REPO_DIR/.venv"
fi
sudo -u "$SERVICE_USER" "$REPO_DIR/.venv/bin/pip" install --quiet --upgrade pip
sudo -u "$SERVICE_USER" "$REPO_DIR/.venv/bin/pip" install --quiet -r "$REPO_DIR/requirements.txt"

# --- 3. systemd service ------------------------------------------------------
echo "==> Installing systemd service"
TMP_UNIT="$(mktemp)"
sed -e "s|__USER__|$SERVICE_USER|g" \
    -e "s|__PROJECT_DIR__|$REPO_DIR|g" \
    "$REPO_DIR/deploy/flighttracker.service" > "$TMP_UNIT"
sudo install -m 0644 "$TMP_UNIT" /etc/systemd/system/flighttracker.service
rm -f "$TMP_UNIT"
sudo systemctl daemon-reload
sudo systemctl enable --now flighttracker.service

# --- 4. Chromium kiosk on the attached screen --------------------------------
echo "==> Configuring Chromium kiosk (autologin + fullscreen dashboard)"
CHROME_BIN="$(command -v chromium || command -v chromium-browser || true)"
if [ -z "$CHROME_BIN" ]; then
    echo "warning: chromium not found; skipping kiosk setup" >&2
else
    # Autologin so the desktop (and therefore the kiosk) comes up unattended.
    sudo mkdir -p /etc/lightdm/lightdm.conf.d
    sudo tee /etc/lightdm/lightdm.conf.d/70-flighttracker-autologin.conf >/dev/null <<EOF
[Seat:*]
autologin-user=$SERVICE_USER
autologin-user-timeout=0
EOF

    # Autostart: wait for the app, then open Chromium fullscreen on it.
    AUTOSTART_DIR="$SERVICE_HOME/.config/autostart"
    mkdir -p "$AUTOSTART_DIR"
    cat > "$AUTOSTART_DIR/flighttracker-kiosk.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=FlightTracker Kiosk
Exec=/bin/sh -c "until curl -sf $APP_URL >/dev/null 2>&1; do sleep 2; done; exec $CHROME_BIN --kiosk --noerrdialogs --disable-session-crashed-bubble --disable-infobars --check-for-update-interval=31536000 $APP_URL"
X-GNOME-Autostart-enabled=true
EOF
    chown "$SERVICE_USER:$SERVICE_USER" "$AUTOSTART_DIR/flighttracker-kiosk.desktop"
fi

# --- Done ---------------------------------------------------------------------
echo
echo "==> Setup complete."
echo "    App status:  systemctl status flighttracker"
echo "    App logs:    journalctl -u flighttracker -f"
echo "    Reboot the Pi to see the dashboard take over the screen."