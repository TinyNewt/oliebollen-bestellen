#!/usr/bin/env python3
"""Omroep voor de oliebollenkraam (Windows): speelt muziek en roept nummers om zodra ze op het klantscherm bij Klaar komen.

Alles wat u kunt instellen (volumes, herhalen, stem, tekst, muziekbron) staat in /admin op de bestelsite.
In dit venster ziet u de stand en kunt u de muziek of de omroep aan/uit zetten. Er is altijd maar een omroep-app tegelijk actief:
start u hem op een tweede plek, dan kiest u daar Overnemen.

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import json
import os
import sys
import time

import omroep_kern as kern

NAAM = "Oliebollen omroep"
STANDAARD_SITE = "https://bestel.arnoldsfunenfoods.nl"


def data_map():
    m = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "OliebollenOmroep")
    os.makedirs(m, exist_ok=True)
    return m


def laad_instellingen(pad=None):
    pad = pad or os.path.join(data_map(), "instellingen.json")
    d = {"url": STANDAARD_SITE, "key": "", "naam": os.environ.get("COMPUTERNAME", "Windows-pc"), "muziekmap": os.path.join(os.path.expanduser("~"), "Music"), "autostart": False}
    try:
        with open(pad, encoding="utf-8") as f:
            d.update({k: v for k, v in json.load(f).items() if k in d})
    except (OSError, ValueError):
        pass
    return d


def bewaar_instellingen(d, pad=None):
    pad = pad or os.path.join(data_map(), "instellingen.json")
    tmp = pad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, pad)


def autostart_zet(aan):
    """Met Windows meestarten via de map Opstarten van de gebruiker (alleen in de .exe)."""
    try:
        import winreg
        sl = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
        if aan and getattr(sys, "frozen", False):
            winreg.SetValueEx(sl, "OliebollenOmroep", 0, winreg.REG_SZ, '"%s"' % sys.executable)
        else:
            try:
                winreg.DeleteValue(sl, "OliebollenOmroep")
            except OSError:
                pass
        winreg.CloseKey(sl)
    except Exception:
        pass


def zelftest():
    """Controleert bij het bouwen dat alle onderdelen in de .exe zitten (geen geluid of internet nodig). Exitcode 0 = goed."""
    import tempfile
    import wave
    import numpy as np
    import edge_tts  # noqa: F401
    import miniaudio
    m = kern.Mixer()
    m.muziek_aan = True
    m.spreek(np.zeros((4410, 2), np.float32))
    m.render(1024)
    d = tempfile.mkdtemp()
    p = os.path.join(d, "t.wav")
    with wave.open(p, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(22050)
        w.writeframes(b"\x00\x10" * 2205)
    pcm = kern.Stem(d, online=lambda *a: (_ for _ in ()).throw(OSError("x")), offline=lambda t, s, pad: open(pad, "wb").write(open(p, "rb").read())).maak("test", "x")
    assert pcm is not None and len(pcm) > 2000
    assert miniaudio.lib_version()
    if getattr(sys, "frozen", False):  # in de .exe moet het pictogram van de website zitten
        assert os.path.exists(os.path.join(sys._MEIPASS, "assets", "icoon.png"))
    return 0


def start_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    inst = laad_instellingen()
    root = tk.Tk()
    root.title(NAAM)
    try:  # hetzelfde pictogram als de website en de bonprinter (wordt bij het bouwen van de .exe gemaakt)
        basis = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        root.icoon = tk.PhotoImage(file=os.path.join(basis, "assets", "icoon.png"))
        root.iconphoto(True, root.icoon)
    except Exception:
        pass
    root.geometry("560x400")
    root.minsize(520, 380)
    sp = {"s": None}
    fout = tk.StringVar(value="")

    def log(*a):
        try:
            with open(os.path.join(data_map(), "omroep.log"), "a", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a) + "\n")
        except OSError:
            pass

    def start_speler(overnemen=False):
        if sp["s"]:
            sp["s"].stop()
            sp["s"] = None
        if len(inst["key"]) < 16:
            fout.set("Vul bij Instellingen de sleutel in (PRINT_KEY uit config.php, minimaal 16 tekens).")
            return
        fout.set("")
        sp["s"] = kern.Speler(inst["url"].rstrip("/"), inst["key"], inst["naam"], inst["muziekmap"], data_map(), log=log, overnemen=overnemen)
        sp["s"].start()

    kop = tk.Label(root, text=NAAM, font=("Segoe UI", 16, "bold"))
    kop.pack(pady=(14, 2))
    stat = tk.Label(root, text="", font=("Segoe UI", 11), wraplength=500, justify="center")
    stat.pack(pady=4)
    nu = tk.Label(root, text="", font=("Segoe UI", 10), fg="#555", wraplength=500, justify="center")
    nu.pack()
    fr = ttk.Frame(root)
    fr.pack(pady=12)
    b_muz = ttk.Button(fr, width=22)
    b_om = ttk.Button(fr, width=22)
    b_muz.grid(row=0, column=0, padx=6, pady=4)
    b_om.grid(row=0, column=1, padx=6, pady=4)
    b_test = ttk.Button(fr, text="Testomroep", width=22, command=lambda: sp["s"] and sp["s"].test_lokaal())
    b_over = ttk.Button(fr, text="Overnemen", width=22, command=lambda: sp["s"] and sp["s"].overnemen())
    b_test.grid(row=1, column=0, padx=6, pady=4)
    b_over.grid(row=1, column=1, padx=6, pady=4)
    tk.Label(root, text="Volume, stem, tekst, herhalen en de muziekbron stelt u in op de bestelsite: /admin, Instellingen, Omroep.", font=("Segoe UI", 9), fg="#555", wraplength=500).pack(pady=6)
    tk.Label(root, textvariable=fout, fg="#b00020", wraplength=500).pack()

    def instellingen():
        w = tk.Toplevel(root)
        w.title("Instellingen")
        w.transient(root)
        w.grab_set()
        v = {k: tk.StringVar(value=str(inst[k])) for k in ("url", "key", "naam", "muziekmap")}
        auto = tk.BooleanVar(value=bool(inst.get("autostart")))
        rijen = [("Adres van de bestelsite", "url"), ("Sleutel (PRINT_KEY)", "key"), ("Naam van deze speler", "naam"), ("Map met muziek", "muziekmap")]
        for i, (t, k) in enumerate(rijen):
            tk.Label(w, text=t).grid(row=i, column=0, sticky="e", padx=8, pady=5)
            ttk.Entry(w, textvariable=v[k], width=44, show="*" if k == "key" else "").grid(row=i, column=1, padx=8, pady=5)
        ttk.Button(w, text="Kiezen...", command=lambda: v["muziekmap"].set(filedialog.askdirectory(initialdir=v["muziekmap"].get()) or v["muziekmap"].get())).grid(row=3, column=2, padx=6)
        ttk.Checkbutton(w, text="Met Windows meestarten", variable=auto).grid(row=4, column=1, sticky="w", padx=8)

        def ok():
            for k in v:
                inst[k] = v[k].get().strip()
            inst["autostart"] = auto.get()
            bewaar_instellingen(inst)
            autostart_zet(inst["autostart"])
            w.destroy()
            start_speler()

        ttk.Button(w, text="Opslaan", command=ok).grid(row=5, column=1, pady=10, sticky="e")

    ttk.Button(root, text="Instellingen...", command=instellingen).pack(pady=4)

    def ververs():
        s = sp["s"]
        if s:
            stat.config(text=s.regel())
            cfg = s.cfg
            muz, om = bool(cfg.get("muziek")), bool(cfg.get("omroep"))
            b_muz.config(text="Muziek stoppen" if muz else "Muziek starten", command=lambda: s.zet(muziek=not muz))
            b_om.config(text="Omroepen uitzetten" if om else "Omroepen aanzetten", command=lambda: s.zet(omroep=not om))
            actief = bool(s.status.get("actief"))
            for b in (b_muz, b_om, b_test):
                b.state(["!disabled"] if actief else ["disabled"])
            b_over.state(["disabled"] if actief or not s.status.get("verbonden") else ["!disabled"])
            nu.config(text=("Nu te horen: " + s.bezig) if s.bezig else ("Stem: " + s.stem.laatste if s.stem.laatste else ""))
        else:
            stat.config(text="Nog niet ingesteld.")
        root.after(1000, ververs)

    def sluit():
        if sp["s"]:
            sp["s"].stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", sluit)
    if len(inst["key"]) < 16:
        root.after(300, instellingen)
    else:
        start_speler()
    ververs()
    root.mainloop()


if __name__ == "__main__":
    if "--zelftest" in sys.argv:
        sys.exit(zelftest())
    start_gui()
