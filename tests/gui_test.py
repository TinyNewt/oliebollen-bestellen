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
print("volgorde in lijst:", [(r[1], r[2]) for r in rijen])
assert [r[2] for r in rijen] == ["#7", "#1", "#2", "#3", "#6"], "op volgorde van afhalen"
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
# zoeken op nummer (ook al meegegeven), naam en telefoon
for tekst, verwacht in (("#6", ["#6"]), ("5", ["#5"]), ("kees", ["#2"]), ("0612", ["#7", "#1", "#2", "#5", "#3", "#6", "#8"])):
    meldingen.clear()
    v.nr.delete(0, "end")
    v.nr.insert(0, tekst)
    v.zoek()
    assert wacht(lambda: not v.bezig and v.zoekmodus and [v.lijst.item(i)["values"][2] for i in v.lijst.get_children()] == verwacht), "zoeken %s" % tekst
    print("zoek", tekst, "->", verwacht)
assert v.b_alles.instate(["disabled"])
# een gevonden bestelling afdrukken
v.nr.delete(0, "end")
v.nr.insert(0, "5")
v.zoek()
assert wacht(lambda: not v.bezig and len(v.lijst.get_children()) == 1)
assert v.lijst.selection() == ("5",), "een resultaat wordt vanzelf geselecteerd"
meldingen.clear()
os.remove(uit) if os.path.exists(uit) else None
v.druk_selectie()
assert wacht(lambda: not v.bezig and any(m[0] == "info" for m in meldingen)), "gevonden bestelling afdrukken"
print("zoekresultaat afdrukken:", meldingen[0][1], "|", meldingen[-1][1])
# niets gevonden
meldingen.clear()
v.nr.delete(0, "end")
v.nr.insert(0, "zzzz")
v.zoek()
assert wacht(lambda: not v.bezig and meldingen)
print("niets:", meldingen[0][0])
# leeg veld = terug naar de dag
v.nr.delete(0, "end")
v.zoek()
assert wacht(lambda: not v.bezig and not v.zoekmodus and len(v.lijst.get_children()) == 5), "terug naar de dag"
assert not v.b_alles.instate(["disabled"])
# voorbeeld
v.lijst.selection_set("3")
v.voorbeeld()
v.root.update()
# andere dag kiezen
v.dag.current(1)
v.laad_dag()
assert wacht(lambda: len(v.lijst.get_children()) == 1), "andere dag"
print("andere dag:", [v.lijst.item(i)["values"][2] for i in v.lijst.get_children()])
print("waarschuwingen:", [m[1][:60] for m in meldingen if m[0]=="waarschuwing"])
print("fouten:", [m for m in meldingen if m[0] == "fout"])
v.root.destroy()
print("GUI-TEST OK")
