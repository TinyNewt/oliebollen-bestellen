"""Test: de waarschuwing bij kraambonnen, en dat een voorbestelling nooit als kraambon wordt afgedrukt. xvfb-run python tests/gui_telaat.py URL SLEUTEL"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import label_config  # noqa: E402
import labelprinter  # noqa: E402

url, sleutel = sys.argv[1], sys.argv[2]
uit = "/tmp/gui-telaat.bin"
label_config.bewaar({"url": url, "sleutel": sleutel, "printer": "bestand:" + uit, "kraam_auto": True})
v = labelprinter.Venster()
meldingen = []
v.mb.askyesno = lambda t, m, **k: (meldingen.append(("vraag", t, m)), True)[1]
v.mb.askokcancel = lambda t, m, **k: (meldingen.append(("sluit", t, m)), False)[1]
v.mb.showinfo = lambda t, m, **k: meldingen.append(("info", t, m))
v.mb.showerror = lambda t, m, **k: meldingen.append(("fout", t, m))
v.mb.showwarning = lambda t, m, **k: meldingen.append(("waarschuwing", t, m))


def wacht(cond, sec=15):
    t = time.time()
    while time.time() - t < sec:
        v.root.update()
        if cond():
            return True
        time.sleep(0.05)
    return False


assert wacht(lambda: v.dagen and len(v.lijst.get_children()) > 0)
# waarschuwing bij het starten met kraambonnen aan
assert wacht(lambda: v.poller is not None), "kraambonnen gestart na bevestiging"
vraag = [m for m in meldingen if m[0] == "vraag" and "AAN" in m[1]]
assert vraag, meldingen
print("startwaarschuwing:", vraag[0][1])
assert v.kraam_label.cget("fg") == "#a8161b" and "KRAAMBONNEN STAAN AAN" in v.root.title()
assert wacht(lambda: v.kraam_tekst.get().startswith("AAN: "), 10), v.kraam_tekst.get()
print("banner:", v.kraam_tekst.get())
# afsluiten met kraambonnen aan: eerst vragen (hier: annuleren)
v.sluiten()
assert any(m[0] == "sluit" for m in meldingen) and v.poller is not None, "blijft open bij annuleren"
v.kraam_var.set(False)
v.kraam_toggle()
assert v.poller is None and v.kraam_tekst.get() == "Uit"

# kraambonnen: alleen K-nummers worden afgedrukt, ook als er een te late voorbestelling (#20) in de wachtrij van het klantscherm staat
if os.path.exists(uit):
    os.remove(uit)
meldingen.clear()
v.kraam_var.set(True)
v.kraam_toggle()
assert wacht(lambda: os.path.exists(uit) and os.path.getsize(uit) > 0, 20)
time.sleep(1.5)
v.root.update()
tekst = v.kraam_tekst.get()
print("kraam:", tekst)
assert "#20" not in tekst and "#2" not in tekst.replace("K12", "")
import json
import urllib.request
req = urllib.request.Request(url + "/api/bon/next", headers={"X-Print-Key": sleutel})
jobs = json.loads(urllib.request.urlopen(req).read().decode())["jobs"]
assert jobs == [], "wachtrij leeg: alles is verwerkt"
v.kraam_var.set(False)
v.kraam_toggle()
print("GUI-KRAAMWAARSCHUWING-TEST OK")
v.root.destroy()
