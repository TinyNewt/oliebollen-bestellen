#!/bin/sh
# Installeert de bonnenprinter op een Raspberry Pi (Raspberry Pi OS / Debian). Draai met: sudo sh install.sh
# Kan veilig opnieuw gedraaid worden (bijvoorbeeld na een update).
set -e
[ "$(id -u)" = 0 ] || { echo "Draai dit met sudo."; exit 1; }
HIER="$(cd "$(dirname "$0")" && pwd)"

apt-get update
apt-get install -y python3 python3-venv python3-pip libusb-1.0-0 fonts-dejavu-core

id bonprinter >/dev/null 2>&1 || useradd --system --home /var/lib/bonprinter --shell /usr/sbin/nologin bonprinter
getent group plugdev >/dev/null || groupadd plugdev
usermod -aG plugdev bonprinter

mkdir -p /opt/bonprinter
[ -d /opt/bonprinter/venv ] || python3 -m venv /opt/bonprinter/venv
/opt/bonprinter/venv/bin/pip install --upgrade pip
/opt/bonprinter/venv/bin/pip install -r "$HIER/requirements.txt"
install -m 755 "$HIER/bonprinter.py" /opt/bonprinter/bonprinter.py
install -m 644 "$HIER/bonlayout.py" /opt/bonprinter/bonlayout.py
install -m 644 "$HIER/bonstandaard.py" /opt/bonprinter/bonstandaard.py
install -m 644 "$HIER/bonsvg.py" /opt/bonprinter/bonsvg.py

if [ ! -f /etc/bonprinter.env ]; then
  install -m 600 -o root -g root "$HIER/bonprinter.env.example" /etc/bonprinter.env
  echo "Vul /etc/bonprinter.env in (BON_URL en BON_KEY) en start dan de dienst:  sudo systemctl restart bonprinter"
fi
install -m 644 "$HIER/systemd/99-brother-ql.rules" /etc/udev/rules.d/99-brother-ql.rules
install -m 644 "$HIER/systemd/bonprinter.service" /etc/systemd/system/bonprinter.service
udevadm control --reload-rules && udevadm trigger
systemctl daemon-reload
systemctl disable bonprinter >/dev/null 2>&1 || true   # de dienst start via udev, alleen als de printer aangesloten is
udevadm trigger --subsystem-match=usb --action=add
echo "Klaar. Testen:  sudo -u bonprinter /opt/bonprinter/venv/bin/python /opt/bonprinter/bonprinter.py --test-print"
