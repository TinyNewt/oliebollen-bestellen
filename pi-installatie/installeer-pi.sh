#!/bin/bash
# Raspberry Pi installatie voor de oliebollenkraam (Raspberry Pi OS Desktop, elke versie: Bullseye, Bookworm, Trixie; X11 of Wayland).
#   1. Klantscherm: start na elke opstart vanzelf, volledig scherm, staand (portrait), zonder dat iemand iets hoeft te doen.
#      U kunt altijd naar het bureaublad: sluit het scherm met Alt+F4, of typ in een terminal:  klantscherm uit
#   2. Bonprinter (optioneel): installeert de Brother QL-570 bonprinter als dienst die bij het opstarten vanzelf start.
# Draai met:  curl -fsSL https://raw.githubusercontent.com/TinyNewt/oliebollen-bestellen/main/pi-installatie/installeer-pi.sh | sudo bash
#   of:       sudo bash installeer-pi.sh      (kan veilig opnieuw gedraaid worden, ook om iets te wijzigen)
set -u
[ "$(id -u)" = 0 ] || { echo "Draai dit met sudo, bijvoorbeeld:  curl -fsSL https://raw.githubusercontent.com/TinyNewt/oliebollen-bestellen/main/pi-installatie/installeer-pi.sh | sudo bash"; exit 1; }
HIER="$(cd "$(dirname "$0")" && pwd)"
CONF=/etc/oliebollen-pi.conf
[ -f "$CONF" ] && . "$CONF"
AUTO=0; [ "${1:-}" = --auto ] && AUTO=1     # --auto: zonder vragen, met de bewaarde instellingen (gebruikt door het automatisch updaten)
REPO=TinyNewt/oliebollen-bestellen
STAAT=/var/lib/oliebollen-pi

vraag() { # vraag "tekst" "standaard" -> antwoord in $ANTW
  [ "$AUTO" = 1 ] && { ANTW="${2:-}"; return; }
  local a; read -r -p "$1${2:+ [$2]}: " a </dev/tty; ANTW="${a:-${2:-}}"
}
janee() { # janee "tekst" "j|n" -> 0 bij ja
  [ "$AUTO" = 1 ] && { [ "$2" = j ]; return; }
  local a; read -r -p "$1 [$( [ "$2" = j ] && echo J/n || echo j/N )]: " a </dev/tty; a="${a:-$2}"; case "$a" in j|J|y|Y|ja|Ja) return 0;; *) return 1;; esac
}
opslaan() { # opslaan NAAM WAARDE: bewaar een antwoord als standaard voor een volgende keer
  touch "$CONF"; chmod 600 "$CONF"; grep -v "^$1=" "$CONF" > "$CONF.tmp" || true
  printf '%s=%q\n' "$1" "$2" >> "$CONF.tmp"; mv "$CONF.tmp" "$CONF"; chmod 600 "$CONF"
}

echo "=== Installatie Raspberry Pi: klantscherm, bonprinter en omroep ==="

# --- Gebruiker van het bureaublad ---
GEBR="${SUDO_USER:-}"; [ "$AUTO" = 1 ] && GEBR="${GEBRUIKER:-}"
if [ -z "$GEBR" ] || [ "$GEBR" = root ]; then vraag "Met welke gebruiker logt de Pi in op het bureaublad?" "${GEBRUIKER:-pi}"; GEBR="$ANTW"; fi
id "$GEBR" >/dev/null 2>&1 || { echo "Gebruiker $GEBR bestaat niet."; exit 1; }
HOME_G="$(getent passwd "$GEBR" | cut -d: -f6)"

# --- Al eerder geinstalleerd? Dan keuze: wijzigen of verwijderen ---
verwijder_klantscherm() {
  /usr/local/bin/klantscherm stop 2>/dev/null
  rm -f /usr/local/bin/klantscherm "$HOME_G/.config/autostart/klantscherm.desktop" "$HOME_G/Desktop/Klantscherm-starten.desktop"
  rm -rf "$HOME_G/.config/klantscherm"
  for f in "$HOME_G/.config/labwc/autostart" "$HOME_G/.config/lxsession/LXDE-pi/autostart"; do
    [ -f "$f" ] && sed -i '/klantscherm start auto/d' "$f"
  done
  echo "Klantscherm verwijderd."
}
verwijder_updater() {
  systemctl disable --now oliebollen-pi-update >/dev/null 2>&1
  rm -f /etc/systemd/system/oliebollen-pi-update.service /usr/local/sbin/oliebollen-pi-update; rm -rf "$STAAT"
  systemctl daemon-reload
}
verwijder_bonprinter() {
  systemctl disable --now bonprinter >/dev/null 2>&1
  rm -f /etc/systemd/system/bonprinter.service /etc/udev/rules.d/99-brother-ql.rules
  rm -rf /opt/bonprinter /var/lib/bonprinter
  if janee "Ook de instellingen (/etc/bonprinter.env, met de printersleutel) verwijderen?" j; then rm -f /etc/bonprinter.env; fi
  userdel bonprinter 2>/dev/null; systemctl daemon-reload; udevadm control --reload-rules 2>/dev/null
  echo "Bonprinter verwijderd."
}
verwijder_omroep() {
  systemctl disable --now omroep >/dev/null 2>&1
  rm -f /etc/systemd/system/omroep.service; rm -rf /opt/omroep
  if janee "Ook de instellingen (/etc/omroep.env) en de muziekmap (/var/lib/omroep) verwijderen?" n; then rm -f /etc/omroep.env; rm -rf /var/lib/omroep; fi
  systemctl daemon-reload
  echo "Omroep verwijderd."
}
GEINSTALLEERD=n; { [ -x /usr/local/bin/klantscherm ] || [ -f /etc/systemd/system/bonprinter.service ] || [ -f /etc/systemd/system/omroep.service ]; } && GEINSTALLEERD=j
if [ "$GEINSTALLEERD" = j ] && [ "$AUTO" = 0 ]; then
  echo
  echo "Er is al iets geinstalleerd (klantscherm: $([ -x /usr/local/bin/klantscherm ] && echo ja || echo nee), bonprinter: $([ -f /etc/systemd/system/bonprinter.service ] && echo ja || echo nee), omroep: $([ -f /etc/systemd/system/omroep.service ] && echo ja || echo nee))."
  echo "  1 = Instellingen wijzigen of bijwerken (adres, sleutel, draairichting, printer toevoegen of andere naam)"
  echo "  2 = Alles verwijderen (klantscherm, bonprinter en omroep)"
  echo "  3 = Alleen het klantscherm verwijderen"
  echo "  4 = Alleen de bonprinter verwijderen"
  echo "  5 = Alleen de omroep verwijderen"
  echo "  6 = Stoppen, niets doen"
  vraag "Keuze" "1"
  case "$ANTW" in
    2) janee "Weet u het zeker? Klantscherm en bonprinter worden van deze Pi gehaald." n && { verwijder_klantscherm; verwijder_bonprinter; verwijder_omroep; verwijder_updater; rm -f "$CONF"; echo "Klaar. Chromium en de andere pakketten blijven staan; automatisch inloggen is niet teruggezet."; }; exit 0;;
    3) verwijder_klantscherm; verwijder_updater; echo "Automatisch updaten is ook uitgezet. Draai dit script opnieuw om het weer in te stellen."; exit 0;;
    4) janee "Weet u het zeker? De bonprinter wordt van deze Pi gehaald." n && { verwijder_bonprinter; opslaan BONPR_EERDER n; }; exit 0;;
    5) janee "Weet u het zeker? De omroep wordt van deze Pi gehaald." n && { verwijder_omroep; opslaan OMROEP_EERDER n; }; exit 0;;
    6) exit 0;;
    *) echo "Instellingen wijzigen: druk Enter om het huidige antwoord te houden.";;
  esac
fi

# --- Vragen ---
echo
echo "-- Klantscherm --"
vraag "Adres van de bestelsite (zonder slash aan het eind)" "${SITE:-https://bestel.arnoldsfunenfoods.nl}"; SITE="${ANTW%/}"
vraag "Sleutel van het klantscherm (KLANT_KEY of KIJKSCHERM_KEY uit config.php; leeg = met inlog)" "${KLANTKEY:-}"; KLANTKEY="$ANTW"
echo "Hoe staat de tv/monitor gedraaid?  1 = linksom gedraaid   2 = rechtsom gedraaid   3 = niet draaien (liggend)"
vraag "Keuze" "${DRAAI:-1}"; DRAAI="$ANTW"
case "$DRAAI" in 1|2|3) ;; *) DRAAI=1;; esac

BONPR=n
echo
echo "-- Bonprinter --"
if janee "Bonprinter (Brother QL-570) op deze Pi installeren?" "${BONPR_EERDER:-n}"; then
  BONPR=j
  vraag "Naam van deze printer (bijv. Voor of Achter; leeg als u maar een printer heeft)" "${PRNAAM:-}"; PRNAAM="$ANTW"
  vraag "Adres van de bestelsite voor de printer" "${BONURL:-$SITE}"; BONURL="${ANTW%/}"
  vraag "Printersleutel (PRINT_KEY uit config.php, minimaal 16 tekens)" "${BONKEY:-}"; BONKEY="$ANTW"
  if [ "${#BONKEY}" -lt 16 ]; then echo "Let op: de sleutel is korter dan 16 tekens, de printer zal niet werken tot u dit in /etc/bonprinter.env aanpast."; fi
fi
OMROEP=n
echo
echo "-- Omroep --"
echo "Speelt muziek en roept nummers om zodra ze op het klantscherm bij Klaar komen (alles stelt u in op /admin). Er mag maar een omroep tegelijk spelen."
if janee "Omroep (muziek en nummers omroepen) op deze Pi starten?" "${OMROEP_EERDER:-n}"; then
  OMROEP=j
  vraag "Naam van deze omroep-speler (ziet u terug in /admin)" "${OMNAAM:-Pi}"; OMNAAM="$ANTW"
  vraag "Adres van de bestelsite voor de omroep" "${OMURL:-$SITE}"; OMURL="${ANTW%/}"
  vraag "Sleutel (PRINT_KEY uit config.php, minimaal 16 tekens)" "${OMKEY:-${BONKEY:-}}"; OMKEY="$ANTW"
  if [ "${#OMKEY}" -lt 16 ]; then echo "Let op: de sleutel is korter dan 16 tekens, de omroep zal niet werken tot u dit in /etc/omroep.env aanpast."; fi
  if janee "Moet deze Pi bij het opstarten de omroep overnemen van een andere speler (bijvoorbeeld een pc)?" "${OMOVERNEMEN:-n}"; then OMOVERNEMEN=j; else OMOVERNEMEN=n; fi
fi
echo
if janee "Bij elke opstart controleren op een nieuwe versie en die vanzelf bijwerken (met dezelfde instellingen)?" "${AUTOUPDATE:-j}"; then AUTOUPDATE=j; else AUTOUPDATE=n; fi
for v in SITE KLANTKEY DRAAI AUTOUPDATE; do opslaan "$v" "${!v}"; done
opslaan GEBRUIKER "$GEBR"
opslaan BONPR_EERDER "$BONPR"
if [ "$BONPR" = j ]; then for v in PRNAAM BONURL BONKEY; do opslaan "$v" "${!v}"; done; fi
opslaan OMROEP_EERDER "$OMROEP"
if [ "$OMROEP" = j ]; then for v in OMNAAM OMURL OMKEY OMOVERNEMEN; do opslaan "$v" "${!v}"; done; fi

# --- Pakketten ---
echo; echo "== Pakketten installeren =="
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y curl util-linux x11-xserver-utils
if ! dpkg -s unclutter-xfixes >/dev/null 2>&1; then   # het oude unclutter werkt niet op Wayland: vervangen door de xfixes-variant
  apt-get remove -y unclutter unclutter-startup >/dev/null 2>&1
  apt-get install -y unclutter-xfixes || apt-get install -y unclutter || echo "(unclutter niet beschikbaar)"
fi
apt-get install -y wlr-randr >/dev/null 2>&1 || echo "(wlr-randr niet beschikbaar: alleen nodig bij Wayland)"
if ! command -v chromium >/dev/null 2>&1 && ! command -v chromium-browser >/dev/null 2>&1; then
  apt-get install -y chromium || apt-get install -y chromium-browser || { echo "Chromium kon niet geinstalleerd worden."; exit 1; }
fi

# --- Starter: /usr/local/bin/klantscherm ---
cat > /usr/local/bin/klantscherm.nieuw <<'STARTER'
#!/bin/bash
# klantscherm [start|uit|aan|stop]   (start = standaard)
CFG="$HOME/.config/klantscherm"; mkdir -p "$CFG"
[ -f "$CFG/config" ] && . "$CFG/config"
case "${1:-start}" in
  uit)  touch "$CFG/uit"; pkill -f "user-data-dir=$CFG/chromium" 2>/dev/null; echo "Klantscherm staat uit: het start niet meer vanzelf. Weer aan:  klantscherm aan"; exit 0;;
  aan)  rm -f "$CFG/uit"; echo "Klantscherm start weer vanzelf bij het opstarten."; exit 0;;
  stop) pkill -f "user-data-dir=$CFG/chromium" 2>/dev/null; exit 0;;
esac
[ "${2:-}" = auto ] && [ -f "$CFG/uit" ] && exit 0      # automatisch starten staat uit
exec 9>"$CFG/lock"; flock -n 9 || exit 0                # maar een keer tegelijk
[ -f "$CFG/uit" ] && rm -f "$CFG/uit"                    # handmatig starten zet automatisch starten weer aan

draai() { # scherm draaien (Wayland of X11)
  [ "${DRAAI:-3}" = 3 ] && return
  if [ -n "${WAYLAND_DISPLAY:-}" ] && command -v wlr-randr >/dev/null 2>&1; then
    local uit; for uit in $(wlr-randr | grep -v '^ ' | awk '{print $1}'); do
      wlr-randr --output "$uit" --transform "$([ "$DRAAI" = 1 ] && echo 90 || echo 270)"; done
  elif command -v xrandr >/dev/null 2>&1; then
    xrandr -o "$([ "$DRAAI" = 1 ] && echo left || echo right)"
  fi
}
draai
command -v xset >/dev/null 2>&1 && [ -z "${WAYLAND_DISPLAY:-}" ] && { xset s off; xset -dpms; xset s noblank; }   # scherm blijft aan
# Muisaanwijzer verbergen. Op Wayland (Trixie) draait het klantscherm via XWayland zodat unclutter kan werken.
EXTRA=""
[ -n "${WAYLAND_DISPLAY:-}" ] && [ -n "${DISPLAY:-}" ] && EXTRA="--ozone-platform=x11"
if [ -n "${DISPLAY:-}" ] && command -v unclutter >/dev/null 2>&1; then
  pkill -x unclutter 2>/dev/null
  { unclutter --timeout 1 --jitter 3 >/dev/null 2>&1 || unclutter -idle 1 -root >/dev/null 2>&1; } &
fi

# Onzichtbare muisaanwijzer, alleen binnen het klantscherm (werkt ook op Wayland, waar unclutter niet werkt)
if [ -d "$HOME/.icons/leeg-cursor/cursors" ]; then
  export XCURSOR_THEME=leeg-cursor XCURSOR_PATH="$HOME/.icons:/usr/share/icons:/usr/share/pixmaps"
  # Nieuwere Chromium (Trixie) leest het cursorthema uit de GTK-instellingen: geef die alleen aan het klantscherm mee
  for g in gtk-3.0 gtk-4.0; do mkdir -p "$CFG/xdg/$g"; printf '[Settings]\ngtk-cursor-theme-name=leeg-cursor\ngtk-cursor-theme-size=24\n' > "$CFG/xdg/$g/settings.ini"; done
  export XDG_CONFIG_HOME="$CFG/xdg"
fi
CHR="$(command -v chromium || command -v chromium-browser)"
URL="$SITE/klantscherm${KLANTKEY:+?key=$KLANTKEY}"
# wacht tot internet er is (maximaal 2 minuten); daarna toch starten, de pagina probeert zelf opnieuw
for i in $(seq 1 60); do curl -fsS -m 5 -o /dev/null "$SITE" 2>/dev/null && break; sleep 2; done
while true; do
  sed -i 's/"exited_cleanly":false/"exited_cleanly":true/; s/"exit_type":"Crashed"/"exit_type":"Normal"/' "$CFG/chromium/Default/Preferences" 2>/dev/null
  "$CHR" $EXTRA --kiosk --noerrdialogs --disable-infobars --disable-session-crashed-bubble --disable-translate --no-first-run \
    --password-store=basic --autoplay-policy=no-user-gesture-required --overscroll-history-navigation=0 --disable-pinch \
    --user-data-dir="$CFG/chromium" "$URL"
  [ $? -eq 0 ] && break          # netjes gesloten (Alt+F4): niet opnieuw starten, u komt op het bureaublad
  sleep 3                        # gecrasht of afgebroken: opnieuw starten
done
STARTER
chmod 755 /usr/local/bin/klantscherm.nieuw && mv -f /usr/local/bin/klantscherm.nieuw /usr/local/bin/klantscherm   # via mv: een draaiend scherm blijft ongestoord

# --- Onzichtbare muisaanwijzer (thema "leeg-cursor", alleen gebruikt door het klantscherm) ---
python3 - "$HOME_G/.icons/leeg-cursor" <<'PY'
import os, struct, sys
d = os.path.join(sys.argv[1], "cursors"); os.makedirs(d, exist_ok=True)
# Xcursor-bestand met een doorzichtig beeld van 1x1 pixel
chunk = struct.pack("<9I", 36, 0xfffd0002, 1, 1, 1, 1, 0, 0, 0) + b"\0\0\0\0"
data = b"Xcur" + struct.pack("<4I", 16, 0x10000, 1, 0xfffd0002) + struct.pack("<2I", 1, 28) + chunk
open(os.path.join(d, "left_ptr"), "wb").write(data)
for n in "default arrow pointer hand hand1 hand2 text xterm ibeam crosshair cross wait watch progress left_ptr_watch help question_arrow move grab grabbing fleur not-allowed no-drop context-menu copy alias cell all-scroll col-resize row-resize n-resize e-resize s-resize w-resize ne-resize nw-resize se-resize sw-resize ew-resize ns-resize nesw-resize nwse-resize top_left_corner top_right_corner bottom_left_corner bottom_right_corner sb_h_double_arrow sb_v_double_arrow zoom-in zoom-out vertical-text".split():
    p = os.path.join(d, n)
    if not os.path.lexists(p): os.symlink("left_ptr", p)
open(os.path.join(sys.argv[1], "index.theme"), "w").write("[Icon Theme]\nName=leeg-cursor\n")
PY
chown -R "$GEBR": "$HOME_G/.icons"

# --- Instellingen en automatisch starten voor de gebruiker ---
sudo -u "$GEBR" mkdir -p "$HOME_G/.config/klantscherm" "$HOME_G/.config/autostart"
umask 077
printf 'SITE=%q\nKLANTKEY=%q\nDRAAI=%q\n' "$SITE" "$KLANTKEY" "$DRAAI" > "$HOME_G/.config/klantscherm/config"
chown "$GEBR": "$HOME_G/.config/klantscherm/config"; umask 022
rm -f "$HOME_G/.config/klantscherm/uit"
cat > "$HOME_G/.config/autostart/klantscherm.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Klantscherm
Exec=/usr/local/bin/klantscherm start auto
X-GNOME-Autostart-enabled=true
DESK
chown "$GEBR": "$HOME_G/.config/autostart/klantscherm.desktop"
# labwc (Bookworm en nieuwer) en LXDE (Bullseye) lezen ook hun eigen lijst; de starter start toch maar een keer
if [ -d /etc/xdg/labwc ] || [ -d "$HOME_G/.config/labwc" ]; then
  sudo -u "$GEBR" mkdir -p "$HOME_G/.config/labwc"
  [ -f "$HOME_G/.config/labwc/autostart" ] || { [ -f /etc/xdg/labwc/autostart ] && sudo -u "$GEBR" cp /etc/xdg/labwc/autostart "$HOME_G/.config/labwc/autostart"; }
  touch "$HOME_G/.config/labwc/autostart"; chown "$GEBR": "$HOME_G/.config/labwc/autostart"
  grep -q 'klantscherm start auto' "$HOME_G/.config/labwc/autostart" || echo '/usr/local/bin/klantscherm start auto &' >> "$HOME_G/.config/labwc/autostart"
fi
if [ -d /etc/xdg/lxsession/LXDE-pi ] || [ -d "$HOME_G/.config/lxsession/LXDE-pi" ]; then
  sudo -u "$GEBR" mkdir -p "$HOME_G/.config/lxsession/LXDE-pi"
  [ -f "$HOME_G/.config/lxsession/LXDE-pi/autostart" ] || { [ -f /etc/xdg/lxsession/LXDE-pi/autostart ] && sudo -u "$GEBR" cp /etc/xdg/lxsession/LXDE-pi/autostart "$HOME_G/.config/lxsession/LXDE-pi/autostart"; }
  touch "$HOME_G/.config/lxsession/LXDE-pi/autostart"; chown "$GEBR": "$HOME_G/.config/lxsession/LXDE-pi/autostart"
  grep -q 'klantscherm start auto' "$HOME_G/.config/lxsession/LXDE-pi/autostart" || echo '@/usr/local/bin/klantscherm start auto' >> "$HOME_G/.config/lxsession/LXDE-pi/autostart"
fi

# snelkoppeling op het bureaublad om het scherm weer te starten
BUR="$HOME_G/Desktop"; [ -d "$BUR" ] || BUR="$(sudo -u "$GEBR" sh -c 'xdg-user-dir DESKTOP' 2>/dev/null || echo "$HOME_G/Desktop")"
if [ -d "$BUR" ]; then
  printf '[Desktop Entry]\nType=Application\nName=Klantscherm starten\nExec=/usr/local/bin/klantscherm start\nTerminal=false\nIcon=video-display\n' > "$BUR/Klantscherm-starten.desktop"
  chown "$GEBR": "$BUR/Klantscherm-starten.desktop"; chmod 755 "$BUR/Klantscherm-starten.desktop"
fi

# automatisch inloggen op het bureaublad en scherm niet uitzetten
if command -v raspi-config >/dev/null 2>&1; then
  raspi-config nonint do_boot_behaviour B4 || echo "(automatisch inloggen kon niet worden ingesteld: zet het zelf aan in raspi-config > System Options > Boot / Auto Login > Desktop Autologin)"
  raspi-config nonint do_blanking 1 || true
else
  echo "(raspi-config niet gevonden: zet automatisch inloggen op het bureaublad zelf aan)"
fi

# --- Bonprinter ---
if [ "$BONPR" = j ]; then
  echo; echo "== Bonprinter installeren =="
  BP="$HIER/../linux-bonprinter"
  if [ ! -f "$BP/install.sh" ]; then   # script is los gedownload (curl): haal de bonprinter-bestanden van GitHub
    TMPD="$(mktemp -d)"; echo "Bonprinter-bestanden downloaden..."
    curl -fsSL https://github.com/TinyNewt/oliebollen-bestellen/archive/refs/heads/main.tar.gz | tar xz -C "$TMPD" || { echo "Downloaden mislukt (is de repo publiek en is er internet?)."; exit 1; }
    BP="$(ls -d "$TMPD"/*/linux-bonprinter | head -1)"
    [ -f "$BP/install.sh" ] || { echo "linux-bonprinter niet gevonden in de download."; exit 1; }
  fi
  sh "$BP/install.sh" || { echo "Installatie van de bonprinter mislukt."; exit 1; }
  zet() { grep -Ev "^#? ?$1=" /etc/bonprinter.env > /etc/bonprinter.env.tmp || true; printf '%s=%s\n' "$1" "$2" >> /etc/bonprinter.env.tmp; cat /etc/bonprinter.env.tmp > /etc/bonprinter.env; rm -f /etc/bonprinter.env.tmp; }
  zet BON_URL "$BONURL"; zet BON_KEY "$BONKEY"
  if [ -n "$PRNAAM" ]; then zet BON_NAME "$PRNAAM"; else grep -Ev "^BON_NAME=" /etc/bonprinter.env > /etc/bonprinter.env.tmp; cat /etc/bonprinter.env.tmp > /etc/bonprinter.env; rm -f /etc/bonprinter.env.tmp; fi
  chmod 600 /etc/bonprinter.env
  systemctl disable bonprinter >/dev/null 2>&1
  systemctl stop bonprinter >/dev/null 2>&1
  udevadm trigger --subsystem-match=usb --action=add; sleep 3   # start de dienst als de printer al aangesloten is
  if grep -qs 2028 /sys/bus/usb/devices/*/idProduct 2>/dev/null; then
    systemctl is-active bonprinter >/dev/null 2>&1 && echo "Printer gevonden: de bonprinter draait." || echo "Printer gevonden, maar de bonprinter draait niet. Kijk met:  journalctl -u bonprinter -n 30"
  else
    echo "Geen printer aangesloten of hij staat uit: de bonprinter start vanzelf zodra de printer aan en aangesloten is."
  fi
fi

# --- Omroep ---
if [ "$OMROEP" = j ]; then
  echo; echo "== Omroep installeren =="
  OM="$HIER/../linux-omroep"
  if [ ! -f "$OM/install.sh" ]; then   # script is los gedownload (curl): haal de omroep-bestanden van GitHub
    TMPO="$(mktemp -d)"; echo "Omroep-bestanden downloaden..."
    curl -fsSL https://github.com/TinyNewt/oliebollen-bestellen/archive/refs/heads/main.tar.gz | tar xz -C "$TMPO" || { echo "Downloaden mislukt (is de repo publiek en is er internet?)."; exit 1; }
    OM="$(ls -d "$TMPO"/*/linux-omroep | head -1)"
    [ -f "$OM/install.sh" ] || { echo "linux-omroep niet gevonden in de download."; exit 1; }
  fi
  OMROEP_GEBRUIKER="$GEBR" sh "$OM/install.sh" || { echo "Installatie van de omroep mislukt."; exit 1; }
  zeto() { grep -Ev "^#? ?$1=" /etc/omroep.env > /etc/omroep.env.tmp || true; printf '%s=%s\n' "$1" "$2" >> /etc/omroep.env.tmp; cat /etc/omroep.env.tmp > /etc/omroep.env; rm -f /etc/omroep.env.tmp; }
  zeto OMROEP_URL "$OMURL"; zeto OMROEP_KEY "$OMKEY"; zeto OMROEP_NAME "$OMNAAM"; zeto OMROEP_OVERNEMEN "$([ "$OMOVERNEMEN" = j ] && echo 1 || echo 0)"
  chmod 600 /etc/omroep.env
  systemctl restart omroep
  sleep 3; systemctl is-active omroep >/dev/null 2>&1 && echo "De omroep draait. Zet muziekbestanden in /var/lib/omroep/muziek en stel alles verder in op /admin." || echo "De omroep draait niet. Kijk met:  journalctl -u omroep -n 30"
fi

# --- Automatisch bijwerken bij het opstarten ---
if [ "$AUTOUPDATE" = j ]; then
  mkdir -p "$STAAT"
  cat > /usr/local/sbin/oliebollen-pi-update <<'UPDATER'
#!/bin/bash
# Draait bij het opstarten: is er een nieuwe versie van de Pi-software op GitHub? Dan bijwerken met de bewaarde instellingen.
REPO=TinyNewt/oliebollen-bestellen; STAAT=/var/lib/oliebollen-pi; LOG=/var/log/oliebollen-pi-update.log
sha() { curl -fsSL -m 20 "https://api.github.com/repos/$REPO/commits?path=$1&per_page=1" 2>/dev/null | grep -m1 '"sha"' | cut -d'"' -f4; }
for i in $(seq 1 30); do curl -fsS -m 5 -o /dev/null https://api.github.com 2>/dev/null && break; sleep 4; done
V="$(sha pi-installatie)-$(sha linux-bonprinter)-$(sha linux-omroep)"
case "$V" in -*|*-|*--*) echo "$(date '+%F %T') versie niet op te halen, overgeslagen" >> "$LOG"; exit 0;; esac
[ "$V" = "$(cat "$STAAT/versie" 2>/dev/null)" ] && exit 0
T="$(mktemp)"
if curl -fsSL -m 60 "https://raw.githubusercontent.com/$REPO/main/pi-installatie/installeer-pi.sh" -o "$T" && bash -n "$T"; then
  echo "$(date '+%F %T') nieuwe versie $V, bijwerken" >> "$LOG"
  OLIEBOLLEN_VERSIE="$V" bash "$T" --auto >> "$LOG" 2>&1 && echo "$(date '+%F %T') bijgewerkt" >> "$LOG" || echo "$(date '+%F %T') bijwerken mislukt" >> "$LOG"
fi
rm -f "$T"; tail -n 300 "$LOG" > "$LOG.tmp" 2>/dev/null && mv "$LOG.tmp" "$LOG"
UPDATER
  chmod 755 /usr/local/sbin/oliebollen-pi-update
  cat > /etc/systemd/system/oliebollen-pi-update.service <<'UNIT'
[Unit]
Description=Oliebollen Pi-software bijwerken
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStartPre=/bin/sleep 45
ExecStart=/usr/local/sbin/oliebollen-pi-update
Nice=10

[Install]
WantedBy=multi-user.target
UNIT
  systemctl daemon-reload; systemctl enable oliebollen-pi-update >/dev/null 2>&1
  # onthoud welke versie nu staat, zodat de eerstvolgende opstart niet onnodig opnieuw installeert
  VNU="${OLIEBOLLEN_VERSIE:-}"
  if [ -z "$VNU" ]; then
    a="$(curl -fsSL -m 20 "https://api.github.com/repos/$REPO/commits?path=pi-installatie&per_page=1" 2>/dev/null | grep -m1 '"sha"' | cut -d'"' -f4)"
    b="$(curl -fsSL -m 20 "https://api.github.com/repos/$REPO/commits?path=linux-bonprinter&per_page=1" 2>/dev/null | grep -m1 '"sha"' | cut -d'"' -f4)"
    c="$(curl -fsSL -m 20 "https://api.github.com/repos/$REPO/commits?path=linux-omroep&per_page=1" 2>/dev/null | grep -m1 '"sha"' | cut -d'"' -f4)"
    [ -n "$a" ] && [ -n "$b" ] && [ -n "$c" ] && VNU="$a-$b-$c"
  fi
  [ -n "$VNU" ] && echo "$VNU" > "$STAAT/versie"
else
  verwijder_updater
fi

echo
echo "=== Klaar ==="
echo "Het klantscherm start bij de volgende opstart vanzelf. Nu direct proberen:  sudo reboot"
echo "Naar het bureaublad:  Alt+F4 (sluit het klantscherm). Niet meer vanzelf starten:  klantscherm uit    Weer aan:  klantscherm aan"
[ "$AUTOUPDATE" = j ] && echo "Automatisch bijwerken staat aan: bij elke opstart wordt gecontroleerd op een nieuwe versie (logboek: /var/log/oliebollen-pi-update.log). Een update werkt door vanaf de volgende opstart."
echo "Staat het scherm de verkeerde kant op? Draai dit script nog eens en kies de andere draairichting."
[ "$OMROEP" = j ] && echo "Omroep: muziekbestanden in /var/lib/omroep/muziek, verder alles in /admin (Instellingen, Omroep). Testen:  sudo systemctl restart omroep; journalctl -u omroep -f"
[ "$BONPR" = j ] && echo "Printer: zet de schakelaar Editor Lite uit, testbon:  sudo -u bonprinter /opt/bonprinter/venv/bin/python /opt/bonprinter/bonprinter.py --test-print"

exit 0
