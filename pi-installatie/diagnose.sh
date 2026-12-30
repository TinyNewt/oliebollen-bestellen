#!/bin/bash
# Laat zien hoe het klantscherm op deze Pi draait (voor het zoeken naar problemen, bijvoorbeeld een zichtbare muisaanwijzer).
# Draai als de gewone gebruiker (zonder sudo), terwijl het klantscherm aan staat:  curl -fsSL https://raw.githubusercontent.com/TinyNewt/oliebollen-bestellen/main/pi-installatie/diagnose.sh | bash
echo "sessie=${XDG_SESSION_TYPE:-?} wayland=${WAYLAND_DISPLAY:-leeg} x11=${DISPLAY:-leeg}"
echo "versie startscript heeft ozone-regel: $(grep -c ozone /usr/local/bin/klantscherm 2>/dev/null)"
echo "cursorthema bestaat: $([ -f "$HOME/.icons/leeg-cursor/cursors/left_ptr" ] && echo ja || echo nee)"
echo "--- unclutter:"; pgrep -a unclutter || echo "draait niet"
echo "--- chromium:"; pgrep -a chromium | head -1 | cut -c1-220 || true
echo "--- labwc:"; labwc --version 2>&1 | head -1
echo "--- pakketten:"; dpkg -l 2>/dev/null | grep -E 'unclutter|xwayland' | awk '{print $2, $3}'
echo "--- os:"; . /etc/os-release; echo "$PRETTY_NAME"
