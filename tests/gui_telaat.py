"""Test: te late bestellingen krijgen geen label, en de waarschuwing bij kraambonnen. xvfb-run python tests/gui_telaat.py URL SLEUTEL"""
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

# vandaag: te laat markeren, geen label
vandaag = time.strftime("%Y-%m-%d")
i = next(k for k, d in enumerate(v.dagen) if d["date"] == vandaag)
v.dag.current(i)
v.laad_dag()
assert wacht(lambda: not v.bezig and {"#20", "#22", "#23"} <= {v.lijst.item(r)["values"][2] for r in v.lijst.get_children()})
rijen = {v.lijst.item(r)["values"][2]: v.lijst.item(r)["values"][5] for r in v.lijst.get_children()}
print("status:", rijen)
assert "TE LAAT" in rijen["#20"] and "TE LAAT" not in rijen["#23"] and "TE LAAT" not in rijen["#22"]
if os.path.exists(uit):
    os.remove(uit)
meldingen.clear()
v.druk_alles()
assert wacht(lambda: not v.bezig and any(m[0] == "info" for m in meldingen))
vraag = [m for m in meldingen if m[0] == "vraag"][0][2]
print("alles afdrukken:", vraag.replace("\n", " "))
assert "overgeslagen" in vraag and "#20" not in vraag
# alleen de te late selecteren: niets afdrukken
meldingen.clear()
if os.path.exists(uit):
    os.remove(uit)
v.lijst.selection_set("20")
v.druk_selectie()
v.root.update()
assert any(m[0] == "info" and "te laat" in m[2] for m in meldingen), meldingen
assert not os.path.exists(uit), "niets naar de printer"
print("selectie te laat:", meldingen[-1][2][:70])
# zoeken vindt hem wel, afdrukken blijft geblokkeerd
meldingen.clear()
v.nr.delete(0, "end")
v.nr.insert(0, "laat")
v.zoek()
assert wacht(lambda: not v.bezig and v.zoekmodus and "20" in v.lijst.get_children())
v.lijst.selection_set("20")
v.druk_selectie()
v.root.update()
assert not os.path.exists(uit)
assert any(m[0] == "info" and "te laat" in m[2] for m in meldingen)
# gisteren
print("GUI-TELAAT-TEST OK")
v.root.destroy()
