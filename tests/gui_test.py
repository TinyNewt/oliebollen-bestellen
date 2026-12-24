"""Test van het venster tegen een draaiende bestelsite (alleen op Linux met Xvfb): xvfb-run python tests/gui_test.py URL SLEUTEL"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import label_config  # noqa: E402
import labelprinter  # noqa: E402

url, sleutel = sys.argv[1], sys.argv[2]
uit = "/tmp/gui-test.bin"
if os.path.exists(uit):
    os.remove(uit)
label_config.bewaar({"url": url, "sleutel": sleutel, "printer": "bestand:" + uit})
v = labelprinter.Venster()
meldingen = []
v.mb.askyesno = lambda t, m, **k: (meldingen.append(("vraag", m)), True)[1]
v.mb.showinfo = lambda t, m, **k: meldingen.append(("info", m))
v.mb.showerror = lambda t, m, **k: meldingen.append(("fout", m))
v.mb.showwarning = lambda t, m, **k: meldingen.append(("waarschuwing", m))


def wacht(cond, sec=15):
    t = time.time()
    while time.time() - t < sec:
        v.root.update()
        if cond():
            return True
        time.sleep(0.05)
    return False


assert wacht(lambda: v.dagen and len(v.lijst.get_children()) > 0), "dagen en bestellingen laden"
print("dagen:", v.dag["values"])
rijen = [v.lijst.item(i)["values"] for i in v.lijst.get_children()]
print("volgorde in lijst:", [(r[0], r[1]) for r in rijen])
assert [r[1] for r in rijen] == ["#7", "#1", "#2", "#3", "#6"], "op volgorde van afhalen"
v.root.update()
v.root.geometry("760x600+0+0")
v.root.update()
try:
    from PIL import ImageGrab
    ImageGrab.grab(xdisplay=os.environ.get("DISPLAY")).crop((0, 0, 760, 600)).save("/tmp/gui-venster.png")
except Exception as e:
    print("geen schermafdruk:", e)
# alles van de dag
v.druk_alles()
assert wacht(lambda: not v.bezig and os.path.exists(uit) and any(m[0] == "info" for m in meldingen)), "alles afdrukken"
print("vraag:", meldingen[0][1])
print("uitkomst:", meldingen[-1][1], "| bytes:", os.path.getsize(uit))
# selectie
os.remove(uit)
meldingen.clear()
v.lijst.selection_set("3")
v.druk_selectie()
assert wacht(lambda: not v.bezig and any(m[0] == "info" for m in meldingen)), "selectie afdrukken"
print("selectie:", meldingen[0][1], "|", meldingen[-1][1])
# losse bestelling op nummer
meldingen.clear()
v.nr.insert(0, "#6")
v.druk_nummer()
assert wacht(lambda: not v.bezig and any(m[0] == "info" for m in meldingen)), "nummer afdrukken"
print("nummer:", meldingen[0][1])
# voorbeeld
v.lijst.selection_set("3")
v.voorbeeld()
v.root.update()
# andere dag kiezen
v.dag.current(1)
v.laad_dag()
assert wacht(lambda: len(v.lijst.get_children()) == 1), "andere dag"
print("andere dag:", [v.lijst.item(i)["values"][1] for i in v.lijst.get_children()])
# onbekend nummer
meldingen.clear()
v.nr.delete(0, "end")
v.nr.insert(0, "999")
v.druk_nummer()
wacht(lambda: not v.bezig and meldingen)
print("onbekend nummer:", meldingen)
print("waarschuwingen:", [m[1][:60] for m in meldingen if m[0]=="waarschuwing"])
print("fouten:", [m for m in meldingen if m[0] == "fout"])
v.root.destroy()
print("GUI-TEST OK")
