#!/bin/sh
# Installeert de omroep op een Raspberry Pi (Raspberry Pi OS / Debian). Draai met: sudo OMROEP_GEBRUIKER=pi sh install.sh
# OMROEP_GEBRUIKER is de gebruiker die op het bureaublad inlogt (standaard: wie sudo gebruikt). Veilig om opnieuw te draaien.
set -e
[ "$(id -u)" = 0 ] || { echo "Draai dit met sudo."; exit 1; }
HIER="$(cd "$(dirname "$0")" && pwd)"
GEBR="${OMROEP_GEBRUIKER:-${SUDO_USER:-}}"
[ -n "$GEBR" ] && [ "$GEBR" != root ] && id "$GEBR" >/dev/null 2>&1 || { echo "Geef de bureaublad-gebruiker op:  sudo OMROEP_GEBRUIKER=pi sh install.sh"; exit 1; }
UID_G="$(id -u "$GEBR")"

apt-get update
apt-get install -y python3 python3-venv python3-pip espeak-ng libasound2-plugins libpulse0 build-essential python3-dev libffi-dev

mkdir -p /opt/omroep /var/lib/omroep/muziek
[ -d /opt/omroep/venv ] || python3 -m venv /opt/omroep/venv
/opt/omroep/venv/bin/pip install --upgrade pip
/opt/omroep/venv/bin/pip install -r "$HIER/requirements.txt"
install -m 755 "$HIER/omroep.py" /opt/omroep/omroep.py
install -m 644 "$HIER/omroep_kern.py" /opt/omroep/omroep_kern.py
chown -R "$GEBR" /var/lib/omroep
usermod -aG audio "$GEBR" 2>/dev/null || true

if [ ! -f /etc/omroep.env ]; then
  install -m 600 -o root -g root "$HIER/omroep.env.example" /etc/omroep.env
  echo "Vul /etc/omroep.env in (OMROEP_URL en OMROEP_KEY) en start dan de dienst:  sudo systemctl restart omroep"
fi
sed -e "s/@GEBRUIKER@/$GEBR/g" -e "s/@UID@/$UID_G/g" "$HIER/systemd/omroep.service" > /etc/systemd/system/omroep.service
chmod 644 /etc/systemd/system/omroep.service
systemctl daemon-reload
systemctl enable omroep >/dev/null 2>&1
echo "Klaar. Zet muziekbestanden in /var/lib/omroep/muziek. Testen:  sudo systemctl restart omroep; journalctl -u omroep -f"
