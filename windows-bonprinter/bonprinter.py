#!/usr/bin/env python3
"""Oliebollen bonprinter voor Windows: print de labels per overzak van de online bestellingen op de Brother QL-570.

Zonder opties opent het venster. Voor de opdrachtregel:
  bonprinter.exe --lijst-printers
  bonprinter.exe --testlabel
  bonprinter.exe --voorbeeld voorbeeld.png
  bonprinter.exe --dag 2026-12-31            alle labels van die dag (op volgorde van afhalen)
  bonprinter.exe --dag 2026-12-31 --een-voor-een   na elk label wachten op Enter (plakken op de zak)
  bonprinter.exe --bestelling 17             alle labels van een bestelling
  ... --naar-map labels                         opslaan als PNG in plaats van printen

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
import argparse
import os
import queue
import sys
import threading

import label_api
import label_config
import label_core
import label_render
import kraam_bon
import label_send

VERSIE = "1.0"


def cli(a):
    c = label_config.laad()
    url, sleutel = a.url or c["url"], a.sleutel or c["sleutel"]
    printer = a.printer or label_send.kies_printer(c["printer"])
    if a.logo or a.logo_weg:
        try:
            label_config.zet_logo("" if a.logo_weg else a.logo)
        except Exception as e:
            print("Fout: dat is geen bruikbare afbeelding (%s)." % e)
            return 1
        print("eigen logo verwijderd" if a.logo_weg else "eigen logo opgeslagen: " + label_config.lokaal_logo())
        return 0
    if a.lijst_printers:
        for n in label_send.lijst_printers():
            print(n)
        return 0
    if a.voorbeeld:
        label_core.testlabel(label_core.site_gegevens({"url": url, "sleutel": sleutel}))[0].save(a.voorbeeld)
        print("voorbeeld opgeslagen:", a.voorbeeld)
        return 0
    if a.testbon:
        gegevens = label_core.site_gegevens({"url": url, "sleutel": sleutel})
        ims = kraam_bon.maak_afdrukken(kraam_bon.voorbeeld(), gegevens.get("brand") or "Arnolds Fun & Foods", gegevens.get("foot") or label_config.voettekst(), c["kraam_indeling"], c["kraam_kopieen"], label_core.zoek_logo(gegevens)[0])
        if a.naar_map:
            os.makedirs(a.naar_map, exist_ok=True)
            for i, im in enumerate(ims):
                im.save(os.path.join(a.naar_map, "testbon-%d.png" % (i + 1)))
            print("%d afbeeldingen opgeslagen in %s" % (len(ims), a.naar_map))
        else:
            label_send.stuur(printer, ims)
            print("testbon afgedrukt op", printer)
        return 0
    if a.testlabel:
        ims = label_core.testlabel(label_core.site_gegevens({"url": url, "sleutel": sleutel}))
        if a.naar_map:
            print(label_core.bewaar_png(ims, [(label_render.voorbeeld_order(), label_render.voorbeeld_label())], a.naar_map)[0])
        else:
            label_core.print_lijst(printer, ims)
            print("testlabel afgedrukt op", printer)
        return 0
    try:
        if a.bestelling:
            data = label_api.haal(url, sleutel, id=a.bestelling)
        elif a.zoek:
            data = label_api.haal(url, sleutel, q=a.zoek)
        elif a.dag:
            data = label_api.haal(url, sleutel, date=a.dag)
        else:
            print("Geef --dag JJJJ-MM-DD of --bestelling NUMMER op, of start het programma zonder opties.")
            return 2
    except label_api.ApiFout as e:
        print("Fout:", e)
        return 1
    lijst = label_core.paren(data)
    if not lijst:
        print("Geen labels gevonden.")
        return 1
    melding = label_core.zoek_logo(data)[1]
    if melding:
        print("Let op:", melding)
    ims = label_core.afbeeldingen(data, lijst)
    if a.naar_map:
        pad = label_core.bewaar_png(ims, lijst, a.naar_map)
        print("%d labels opgeslagen in %s" % (len(pad), a.naar_map))
        return 0
    if not printer:
        print("Geen printer gevonden. Geef er een op met --printer 'Brother QL-570'.")
        return 1
    if a.een_voor_een and len(ims) > 1:
        for k, im in enumerate(ims):
            label_core.print_lijst(printer, [im])
            o, lb = lijst[k]
            print("label %d van %d afgedrukt: A%s %s (zak %s/%s)" % (k + 1, len(ims), o["id"], o.get("name") or "", lb["n"], lb["of"]))
            if k + 1 < len(ims):
                try:
                    if input("Plak het op de zak. Enter = volgende label, s + Enter = stoppen: ").strip().lower().startswith("s"):
                        print("gestopt na %d labels" % (k + 1))
                        return 0
                except EOFError:
                    print("gestopt na %d labels" % (k + 1))
                    return 0
        print("klaar: %d labels afgedrukt op %s" % (len(ims), printer))
        return 0
    label_core.print_lijst(printer, ims, lambda k, n: print("label %d van %d" % (k, n)))
    print("klaar: %d labels afgedrukt op %s" % (len(ims), printer))
    return 0


class Venster:
    def __init__(self):
        import tkinter as tk
        from tkinter import messagebox, ttk
        self.tk, self.ttk, self.mb = tk, ttk, messagebox
        self.root = tk.Tk()
        self.root.title("Oliebollen bonprinter %s" % VERSIE)
        try:  # hetzelfde pictogram als de website (wordt bij het bouwen van de .exe gemaakt)
            self.icoon = tk.PhotoImage(file=label_render.pad_bij_programma("assets", "icoon.png"))
            self.root.iconphoto(True, self.icoon)
        except Exception:
            pass
        self.root.geometry("760x600")
        self.q = queue.Queue()
        self.zoekmodus = False
        self.cfg = label_config.laad()
        self.data = None
        self.dagen = []
        self.bezig = False
        self.poller = None
        self.bouw()
        self.root.after(100, self.poll)
        if not self.cfg["url"] or not self.cfg["sleutel"]:
            self.root.after(300, self.instellingen)
        else:
            self.ververs()
            if self.cfg.get("kraam_auto"):
                self.root.after(700, self.kraam_startwaarschuwing)
        self.root.protocol("WM_DELETE_WINDOW", self.sluiten)

    # --- opbouw ---
    def bouw(self):
        tk, ttk = self.tk, self.ttk
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Dag:").pack(side="left")
        self.dag = ttk.Combobox(top, state="readonly", width=42)
        self.dag.pack(side="left", padx=6)
        self.dag.bind("<<ComboboxSelected>>", lambda e: self.laad_dag())
        ttk.Label(top, text="Tijdblok:").pack(side="left", padx=(12, 0))
        self.blok = ttk.Combobox(top, state="readonly", width=24)
        self.blok.pack(side="left", padx=6)
        self.blok.bind("<<ComboboxSelected>>", lambda e: self.blok_gewijzigd())
        self.blokken = []
        ttk.Button(top, text="Verversen", command=self.ververs).pack(side="left")
        ttk.Button(top, text="Instellingen", command=self.instellingen).pack(side="right")

        mid = ttk.Frame(self.root, padding=(8, 0))
        mid.pack(fill="both", expand=True)
        kol = ("dag", "tijd", "nr", "naam", "zakken", "betaald")
        self.lijst = ttk.Treeview(mid, columns=kol, show="headings", selectmode="extended")
        for k, t, w in (("dag", "Dag", 90), ("tijd", "Tijdblok", 110), ("nr", "Nr", 50), ("naam", "Naam", 250), ("zakken", "Overzakken", 85), ("betaald", "Betaling", 110)):
            self.lijst.heading(k, text=t)
            self.lijst.column(k, width=w, anchor="w")
        self.lijst.bind("<Double-1>", lambda e: self.druk_selectie())
        sb = ttk.Scrollbar(mid, orient="vertical", command=self.lijst.yview)
        self.lijst.configure(yscrollcommand=sb.set)
        self.lijst.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")

        knoppen = ttk.Frame(self.root, padding=8)
        knoppen.pack(fill="x")
        self.b_alles = ttk.Button(knoppen, text="Alle labels van deze dag afdrukken", command=self.druk_alles)
        self.b_alles.pack(side="left")
        self.b_sel = ttk.Button(knoppen, text="Geselecteerde bestellingen afdrukken", command=self.druk_selectie)
        self.b_sel.pack(side="left", padx=6)
        ttk.Button(knoppen, text="Voorbeeld", command=self.voorbeeld).pack(side="left")

        een = ttk.Frame(self.root, padding=(8, 0, 8, 4))
        een.pack(fill="x")
        ttk.Label(een, text="Bestelling zoeken (nummer, naam of telefoon):").pack(side="left")
        self.nr = ttk.Entry(een, width=22)
        self.nr.pack(side="left", padx=6)
        self.nr.bind("<Return>", lambda e: self.zoek())
        ttk.Button(een, text="Zoeken", command=self.zoek).pack(side="left")
        ttk.Button(een, text="Testlabel", command=self.test).pack(side="right")
        ttk.Button(een, text="Teksten aanpassen", command=self.open_map).pack(side="right", padx=6)

        kr = ttk.LabelFrame(self.root, text="Bonnen van de kraam", padding=(8, 4))
        kr.pack(fill="x", padx=8, pady=(4, 4), side="bottom")
        self.kraam_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(kr, text="Automatisch afdrukken (laat dit programma open)", variable=self.kraam_var, command=self.kraam_toggle).pack(side="left")
        ttk.Button(kr, text="Testbon", command=self.testbon).pack(side="right")
        self.kraam_tekst = tk.StringVar(value="Uit")
        self.kraam_label = tk.Label(kr, textvariable=self.kraam_tekst, anchor="w")
        self.kraam_label.pack(side="left", padx=12, fill="x", expand=True)
        self.kraam_standaardkleur = self.kraam_label.cget("fg")

        self.status = tk.StringVar(value="")
        ttk.Label(self.root, textvariable=self.status, padding=(8, 4), relief="sunken", anchor="w").pack(fill="x", side="bottom")

    # --- hulp ---
    def zet(self, tekst):
        self.status.set(tekst)

    def poll(self):
        try:
            while True:
                self.q.get_nowait()()
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def thread(self, werk, klaar, bezig_tekst):
        """werk() draait op de achtergrond; klaar(resultaat, fout) op het scherm."""
        if self.bezig:
            return
        self.bezig = True
        self.zet(bezig_tekst)

        def run():
            try:
                r, f = werk(), None
            except Exception as e:  # alles netjes melden in plaats van stil crashen
                r, f = None, e
            self.q.put(lambda: self.klaar(klaar, r, f))
        threading.Thread(target=run, daemon=True).start()

    def klaar(self, klaar, r, f):
        self.bezig = False
        klaar(r, f)

    def fout(self, f):
        self.zet("Mislukt: %s" % f)
        self.mb.showerror("Mislukt", str(f))

    # --- gegevens ---
    def ververs(self):
        self.thread(lambda: label_api.haal(self.cfg["url"], self.cfg["sleutel"]), self.na_ververs, "Bezig met ophalen ...")

    def na_ververs(self, data, f):
        if f:
            return self.fout(f)
        self.dagen = data.get("dates", [])
        self.dag["values"] = [label_core.tekst_dag(d) for d in self.dagen]
        if self.dagen:
            i = next((k for k, d in enumerate(self.dagen) if d["date"] == data.get("date")), 0)
            self.dag.current(i)
            self.toon(data)
        else:
            self.dag.set("")
            self.toon({"orders": []})
            self.zet("Er zijn geen betaalde bestellingen om af te drukken.")

    def laad_dag(self):
        i = self.dag.current()
        if i < 0:
            return
        d = self.dagen[i]["date"]
        self.thread(lambda: self.haal_met_logo(date=d), lambda r, f: self.fout(f) if f else self.toon(r), "Bezig met ophalen ...")

    def haal_met_logo(self, **q):
        data = label_api.haal(self.cfg["url"], self.cfg["sleutel"], **q)
        data["_logomelding"] = label_core.zoek_logo(data)[1]  # in de achtergrond: het logo kan van internet komen
        return data

    def toon(self, data, zoektekst=None):
        self.data = data
        self.zoekmodus = zoektekst is not None
        self.b_alles.state(["disabled"] if self.zoekmodus else ["!disabled"])
        self.zet_blokken(data)
        self.lijst.delete(*self.lijst.get_children())
        for o in self.zichtbaar():
            st = "Al meegegeven" if o.get("done") else ("Betaald" if o.get("paid") else "Nog te betalen")
            self.lijst.insert("", "end", iid=str(o["id"]), values=(label_render.dag_tekst(o["date"]), label_render.tijd_tekst(o["slot"]), "A%s" % o["id"], o["name"], len(o.get("labels", [])), st))
        zicht = self.zichtbaar()
        n = sum(len(o.get("labels", [])) for o in zicht if not o.get("done"))
        aantal = label_core.meervoud(len(zicht), "bestelling", "bestellingen")
        if self.zoekmodus:
            if len(data.get("orders", [])) == 1:
                self.lijst.selection_set(self.lijst.get_children())
            self.zet("%s gevonden voor '%s'. Klik de bestelling aan en druk af (of dubbelklik). Wis het zoekveld en druk op Zoeken om terug te gaan naar de dagen." % (aantal, zoektekst))
        else:
            self.zet("%s, %s. Ze worden afgedrukt op volgorde van afhalen." % (aantal, label_core.meervoud(n, "label", "labels")) + ("  LET OP: geen logo! Zie Instellingen > Logo kiezen." if data.get("_logomelding") else ""))
        if data.get("_logomelding") and not getattr(self, "_logo_gemeld", False):
            self._logo_gemeld = True
            self.mb.showwarning("Geen logo", data["_logomelding"])

    # --- afdrukken ---
    def printer(self):
        p = label_send.kies_printer(self.cfg.get("printer", ""))
        if not p:
            self.mb.showwarning("Geen printer", "Kies bij Instellingen de printer (de Brother QL-570).")
        return p

    def druk(self, lijst, data, titel):
        if not lijst:
            self.mb.showinfo("Niets te doen", "Er zijn geen labels om af te drukken. Bestellingen die al zijn meegegeven worden niet meer afgedrukt.")
            return
        p = self.printer()
        if not p:
            return
        modus = self.kies_modus(label_core.meervoud(len(lijst), "label", "labels"), titel, p)
        if not modus:
            return
        self.cfg["druk_modus"] = modus
        try:
            label_config.bewaar(self.cfg)
        except OSError:
            pass
        een = modus == "een" and len(lijst) > 1

        def werk():
            ims = label_core.afbeeldingen(data, lijst)
            if not een:
                label_core.print_lijst(p, ims, lambda k, n: self.q.put(lambda: self.zet("Label %d van %d afgedrukt" % (k, n))))
                return len(ims)
            gedaan = 0
            for k, im in enumerate(ims):
                label_core.print_lijst(p, [im])
                gedaan = k + 1
                if gedaan >= len(ims):
                    break
                if not self.wacht_volgende(lijst, k):
                    break
            return gedaan

        def klaar(n, f):
            if f:
                return self.fout(f)
            self.zet("Klaar: %s afgedrukt." % label_core.meervoud(n, "label", "labels"))
            self.mb.showinfo("Klaar", "%s afgedrukt." % label_core.meervoud(n, "label", "labels"))
        self.thread(werk, klaar, "Bezig met tekenen en afdrukken ...")

    def kies_modus(self, aantal, titel, printer):
        """Vraagt hoe er afgedrukt wordt: achter elkaar of een voor een. Geeft 'samen', 'een' of None (annuleren)."""
        tk, ttk = self.tk, self.ttk
        w = tk.Toplevel(self.root)
        w.title("Afdrukken")
        w.transient(self.root)
        w.resizable(False, False)
        ttk.Label(w, text="%s afdrukken voor %s op %s?" % (aantal, titel, printer), padding=(12, 12, 12, 6), wraplength=420).pack(anchor="w")
        var = tk.StringVar(value=self.cfg.get("druk_modus", "samen"))
        ttk.Radiobutton(w, text="Achter elkaar (alles in een keer)", variable=var, value="samen").pack(anchor="w", padx=16)
        ttk.Radiobutton(w, text="Een voor een (na elk label wacht ik op u, zodat u het meteen op de zak plakt)", variable=var, value="een").pack(anchor="w", padx=16, pady=(2, 8))
        uit = {"modus": None}

        def ok():
            uit["modus"] = var.get()
            w.destroy()
        rij = ttk.Frame(w, padding=12)
        rij.pack(fill="x")
        b = ttk.Button(rij, text="Afdrukken", command=ok)
        b.pack(side="right")
        ttk.Button(rij, text="Annuleren", command=w.destroy).pack(side="right", padx=6)
        w.bind("<Return>", lambda e: ok())
        w.bind("<Escape>", lambda e: w.destroy())
        b.focus_set()
        w.grab_set()
        self.root.wait_window(w)
        return uit["modus"]

    def wacht_volgende(self, lijst, k):
        """Draait op de achtergrond: toont na label k (0-based) een venstertje en wacht tot de gebruiker Volgende of Stop kiest. True = door."""
        klaar = threading.Event()
        antwoord = {"door": False}

        def beschrijf(i):
            o, lb = lijst[i]
            zak = " (zak %d van %d)" % (lb["n"], lb["of"]) if lb.get("of", 1) > 1 else ""
            return "A%s %s%s" % (o["id"], o.get("name") or "", zak)

        def toon():
            tk, ttk = self.tk, self.ttk
            w = tk.Toplevel(self.root)
            w.title("Een voor een afdrukken")
            w.transient(self.root)
            w.attributes("-topmost", True)
            w.resizable(False, False)

            def kies(door):
                antwoord["door"] = door
                w.destroy()
                klaar.set()
            ttk.Label(w, text="Label %d van %d is afgedrukt:\n%s\n\nPlak het op de zak.\nVolgende: %s" % (k + 1, len(lijst), beschrijf(k), beschrijf(k + 1)),
                      padding=14, justify="left").pack(anchor="w")
            rij = ttk.Frame(w, padding=(14, 0, 14, 12))
            rij.pack(fill="x")
            b = ttk.Button(rij, text="Volgende label afdrukken", command=lambda: kies(True))
            b.pack(side="right")
            ttk.Button(rij, text="Stoppen", command=lambda: kies(False)).pack(side="right", padx=6)
            w.bind("<Return>", lambda e: kies(True))
            w.bind("<space>", lambda e: kies(True))
            w.protocol("WM_DELETE_WINDOW", lambda: kies(False))
            b.focus_force()
            self.zet("Label %d van %d afgedrukt, wacht op u" % (k + 1, len(lijst)))
        self.q.put(toon)
        klaar.wait()
        return antwoord["door"]

    def blok_slot(self):
        """Het gekozen tijdblok (zoals de site het noemt), of None voor de hele dag."""
        i = self.blok.current()
        return self.blokken[i - 1] if 0 < i <= len(self.blokken) else None

    def zichtbaar(self):
        s = self.blok_slot()
        return [o for o in (self.data or {}).get("orders", []) if s is None or o.get("slot") == s]

    def zet_blokken(self, data):
        """Vult de keuzelijst met de tijdblokken van deze dag (niet bij zoeken) en houdt de keuze vast als dat blok er nog is."""
        oud = self.blok_slot() if self.blokken else None
        tel = {}
        if not self.zoekmodus:
            for o in data.get("orders", []):
                if not o.get("done"):
                    tel[o.get("slot")] = tel.get(o.get("slot"), 0) + 1
        self.blokken = list(tel)
        self.blok["values"] = ["Hele dag"] + ["%s (%d)" % (label_render.tijd_tekst(s), tel[s]) for s in self.blokken]
        self.blok.current(self.blokken.index(oud) + 1 if oud in self.blokken else 0)
        self.blok.state(["disabled"] if self.zoekmodus else ["!disabled"])
        self.knop_tekst()

    def knop_tekst(self):
        s = self.blok_slot()
        self.b_alles.configure(text="Labels van tijdblok %s afdrukken" % label_render.tijd_tekst(s) if s else "Alle labels van deze dag afdrukken")

    def blok_gewijzigd(self):
        if self.data:
            self.toon(self.data, None)

    def druk_alles(self):
        if not self.data or self.zoekmodus:
            return
        s = self.blok_slot()
        titel = ("tijdblok " + label_render.tijd_tekst(s)) if s else (self.dag.get().split(" (")[0] or "deze dag")
        self.druk(label_core.paren(self.data, None, s), self.data, titel)

    def druk_selectie(self):
        if not self.data:
            return
        ids = {int(i) for i in self.lijst.selection()}
        if not ids:
            self.mb.showinfo("Selecteer eerst", "Klik eerst op een of meer bestellingen in de lijst (Ctrl of Shift voor meer).")
            return
        titel = label_core.meervoud(len(ids), "bestelling", "bestellingen")
        self.druk(label_core.paren(self.data, ids), self.data, titel)

    def zoek(self):
        t = self.nr.get().strip()
        if not t:
            return self.laad_dag() if self.dagen else self.ververs()
        if self.bezig:
            return

        def klaar(r, f):
            if f:
                return self.fout(f)
            if not r.get("orders"):
                self.zet("Niets gevonden voor '%s'." % t)
                self.mb.showinfo("Zoeken", "Geen bestelling gevonden voor '%s'.\nZoek op bestelnummer, naam of (deel van het) telefoonnummer. Alleen betaalde bestellingen hebben een label." % t)
                return
            self.toon(r, t)
        self.thread(lambda: self.haal_met_logo(q=t), klaar, "Bezig met zoeken ...")

    def voorbeeld(self):
        from PIL import ImageTk
        if not self.data:
            return
        sel = self.lijst.selection()
        lijst = label_core.paren(self.data, {int(sel[0])} if sel else None)[:1]
        if not lijst:
            self.mb.showinfo("Voorbeeld", "Selecteer eerst een bestelling.")
            return
        im = label_core.afbeeldingen(self.data, lijst)[0]
        w = self.tk.Toplevel(self.root)
        w.title("Voorbeeld: bestelling A%s, zak %s" % (lijst[0][0]["id"], lijst[0][1]["n"]))
        # het hele label moet in beeld passen (anders ziet u de groet onderaan pas na scrollen): half formaat, of iets kleiner op een laag scherm (scrollen kan ook met het muiswiel)
        ruimte = max(400, w.winfo_screenheight() - 160)
        f = max(0.4, min(0.5, ruimte / float(im.size[1] + 40)))
        bw, bh = int(im.size[0] * f), int(im.size[1] * f)
        c = self.tk.Canvas(w, width=bw + 20, height=min(ruimte, bh + 20), bg="#888")
        s = self.ttk.Scrollbar(w, orient="vertical", command=c.yview)
        c.configure(yscrollcommand=s.set, scrollregion=(0, 0, bw + 20, bh + 20))
        w._foto = ImageTk.PhotoImage(im.resize((bw, bh)))
        c.create_image(10, 10, image=w._foto, anchor="nw")
        c.bind("<MouseWheel>", lambda e: c.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        c.pack(side="left", fill="both", expand=True)
        s.pack(side="left", fill="y")

    def test(self):
        p = self.printer()
        if not p:
            return
        def werk():
            data = self.data or label_core.site_gegevens(self.cfg)
            label_core.print_lijst(p, label_core.testlabel(data))
            return label_core.zoek_logo(data)[1]

        def klaar(melding, f):
            if f:
                return self.fout(f)
            self.zet("Testlabel afgedrukt op %s" % p + ("  LET OP: geen logo!" if melding else ""))
            if melding:
                self.mb.showwarning("Geen logo", melding)
        self.thread(werk, klaar, "Testlabel wordt afgedrukt ...")

    # --- bonnen van de kraam ---
    def kraam_toggle(self):
        if self.kraam_var.get():
            if not self.cfg["url"] or len(self.cfg["sleutel"]) < 16:
                self.kraam_var.set(False)
                self.mb.showinfo("Kraambonnen", "Vul eerst bij Instellingen het adres en de sleutel in.")
                return
            if not self.mb.askyesno("Kraambonnen aanzetten", "Dit programma drukt dan elke bestelling aan de kraam automatisch af (bon en/of sticker).\n\nZet dit alleen aan als de Raspberry Pi dat niet ook doet, anders komen de bonnen dubbel.\n\nDoorgaan?"):
                self.kraam_var.set(False)
                return
            self.cfg["kraam_auto"] = True
            label_config.bewaar(self.cfg)
            self.kraam_start()
        else:
            self.cfg["kraam_auto"] = False
            label_config.bewaar(self.cfg)
            self.kraam_stop()

    KRAAM_WAARSCHUWING = ("Let op: dit programma drukt nu ELKE bestelling aan de kraam automatisch af.\n\n"
                          "Doet de Raspberry Pi dat ook, dan komt elke bon dubbel. Zet het dan op een van de twee uit.\n\n"
                          "Het programma moet open blijven, anders komen er geen bonnen.")

    def kraam_startwaarschuwing(self):
        """Bij het starten van het programma: kraambonnen stonden aan. Eerst vragen, zodat niemand per ongeluk dubbele bonnen krijgt."""
        if self.kraam_var.get() or self.poller:
            return
        if self.mb.askyesno("Kraambonnen staan AAN", self.KRAAM_WAARSCHUWING + "\n\nAan laten staan?", icon="warning"):
            self.kraam_var.set(True)
            self.kraam_start()
        else:
            self.cfg["kraam_auto"] = False
            label_config.bewaar(self.cfg)
            self.kraam_stop()

    def sluiten(self):
        if self.poller and not self.mb.askokcancel("Kraambonnen staan aan", "Als u het programma afsluit, worden er GEEN kraambonnen meer afgedrukt.\n\nToch afsluiten?", icon="warning"):
            return
        self.kraam_stop()
        self.root.destroy()

    def kraam_start(self):
        self.kraam_stop()
        self.poller = kraam_bon.Poller(lambda: dict(self.cfg), self.kraam_melding)
        self.poller.start()
        self.kraam_label.configure(fg="#a8161b", font=("TkDefaultFont", 9, "bold"))
        self.root.title("Oliebollen bonprinter %s  -  KRAAMBONNEN STAAN AAN" % VERSIE)

    def kraam_stop(self):
        if self.poller:
            self.poller.stop.set()
            self.poller = None
        self.kraam_tekst.set("Uit")
        self.kraam_label.configure(fg=self.kraam_standaardkleur, font="TkDefaultFont")
        self.root.title("Oliebollen bonprinter %s" % VERSIE)

    def kraam_melding(self, tekst, ok):
        """Wordt vanuit de achtergrondtaak aangeroepen: de tekst komt op het scherm via de wachtrij."""
        poller = self.poller
        self.q.put(lambda: self.kraam_tekst.set("AAN: " + tekst) if self.poller is poller and poller is not None else None)

    def testbon(self):
        p = self.printer()
        if not p:
            return

        def werk():
            data = self.data or label_core.site_gegevens(self.cfg)
            logo, melding = label_core.zoek_logo(data)
            ims = kraam_bon.maak_afdrukken(kraam_bon.voorbeeld(), data.get("brand") or "Arnolds Fun & Foods", data.get("foot") or label_config.voettekst(), self.cfg.get("kraam_indeling", "beide"), int(self.cfg.get("kraam_kopieen") or 1), logo)
            label_send.stuur(p, ims)
            return melding

        def klaar(melding, f):
            if f:
                return self.fout(f)
            self.zet("Testbon afgedrukt." + ("  LET OP: geen logo op de sticker!" if melding else ""))
            if melding:
                self.mb.showwarning("Geen logo", melding)
        self.thread(werk, klaar, "Testbon afdrukken ...")

    def open_map(self):
        """Venster om de tip en de groet op het label aan te passen (geen Kladblok nodig)."""
        tk, ttk = self.tk, self.ttk
        tip, groet = label_config.teksten()
        voet = label_config.voettekst()
        w = tk.Toplevel(self.root)
        w.title("Teksten op het label")
        w.transient(self.root)
        w.grab_set()
        f = ttk.Frame(w, padding=12)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="Tip (een laatste regel die met > begint komt in het kader met het potlood):").pack(anchor="w")
        t1 = tk.Text(f, width=64, height=9, wrap="word")
        t1.insert("1.0", tip)
        t1.pack(pady=(2, 10))
        ttk.Label(f, text="Groet onderaan ({jaar} wordt het nieuwe jaar, {bedrijf} de bedrijfsnaam):").pack(anchor="w")
        t2 = tk.Text(f, width=64, height=4, wrap="word")
        t2.insert("1.0", groet)
        t2.pack(pady=(2, 10))
        ttk.Label(f, text="Voettekst onderaan de bon van de kraam:").pack(anchor="w")
        t3 = tk.Text(f, width=64, height=3, wrap="word")
        t3.insert("1.0", voet)
        t3.pack(pady=(2, 10))
        knoppen = ttk.Frame(f)
        knoppen.pack(fill="x")

        def standaard():
            t1.delete("1.0", "end")
            t2.delete("1.0", "end")
            t1.insert("1.0", label_render.STANDAARD_TIP)
            t2.insert("1.0", label_render.STANDAARD_GROET)
            t3.delete("1.0", "end")
            t3.insert("1.0", kraam_bon.STANDAARD_VOET)

        def opslaan():
            label_config.bewaar_teksten(t1.get("1.0", "end"), t2.get("1.0", "end"))
            label_config.bewaar_voettekst(t3.get("1.0", "end"))
            w.destroy()
            self.zet("Teksten opgeslagen. Ze staan op de volgende labels.")
        ttk.Button(knoppen, text="Standaardtekst terugzetten", command=standaard).pack(side="left")
        ttk.Button(knoppen, text="Opslaan", command=opslaan).pack(side="right")
        ttk.Button(knoppen, text="Annuleren", command=w.destroy).pack(side="right", padx=6)

    def instellingen(self):
        tk, ttk = self.tk, self.ttk
        w = tk.Toplevel(self.root)
        w.title("Instellingen")
        w.transient(self.root)
        w.grab_set()
        f = ttk.Frame(w, padding=12)
        f.pack(fill="both", expand=True)
        velden = {}
        for r, (k, t, extra) in enumerate((("url", "Adres van de bestelsite", {}), ("sleutel", "Sleutel (PRINT_KEY uit config.php)", {"show": "*"}))):
            ttk.Label(f, text=t).grid(row=r, column=0, sticky="w", pady=4)
            e = ttk.Entry(f, width=46, **extra)
            e.insert(0, self.cfg.get(k, ""))
            e.grid(row=r, column=1, padx=8)
            velden[k] = e
        zicht = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Sleutel zichtbaar maken", variable=zicht, command=lambda: velden["sleutel"].configure(show="" if zicht.get() else "*")).grid(row=1, column=2, sticky="w")
        ttk.Label(f, text="Printer").grid(row=2, column=0, sticky="w", pady=4)
        namen = label_send.lijst_printers()
        pr = ttk.Combobox(f, width=43, values=namen)
        pr.set(label_send.kies_printer(self.cfg.get("printer", "")))
        pr.grid(row=2, column=1, padx=8)

        ttk.Label(f, text="Logo bovenaan").grid(row=3, column=0, sticky="w", pady=4)
        lg = ttk.Frame(f)
        lg.grid(row=3, column=1, sticky="w", padx=8)
        lgtxt = tk.StringVar()

        def logotekst():
            p = label_config.lokaal_logo()
            lgtxt.set(("Eigen logo: " + os.path.basename(p)) if p else "Het logo van de site")
        logotekst()
        ttk.Label(lg, textvariable=lgtxt, width=24).pack(side="left")

        def kies():
            from tkinter import filedialog
            pad = filedialog.askopenfilename(parent=w, title="Kies uw logo", filetypes=[("Afbeelding", "*.png *.jpg *.jpeg *.webp *.bmp *.gif"), ("Alle bestanden", "*.*")])
            if pad:
                try:
                    label_config.zet_logo(pad)
                except Exception as e:
                    self.mb.showerror("Logo", "Dat is geen bruikbare afbeelding: %s" % e)
                logotekst()

        def weg():
            label_config.zet_logo("")
            logotekst()
        ttk.Button(lg, text="Kies logo ...", command=kies).pack(side="left", padx=4)
        ttk.Button(lg, text="Verwijderen", command=weg).pack(side="left")

        ttk.Label(f, text="Bon van de kraam").grid(row=4, column=0, sticky="w", pady=4)
        kb = ttk.Frame(f)
        kb.grid(row=4, column=1, sticky="w", padx=8)
        namen_ind = dict((k, t) for k, t in kraam_bon.INDELINGEN)
        ind = ttk.Combobox(kb, width=16, state="readonly", values=[t for _, t in kraam_bon.INDELINGEN])
        ind.set(namen_ind.get(self.cfg.get("kraam_indeling", "beide"), "Bon en sticker"))
        ind.pack(side="left")
        ttk.Label(kb, text="  Aantal bonnen:").pack(side="left")
        kop = ttk.Spinbox(kb, from_=1, to=5, width=3)
        kop.set(self.cfg.get("kraam_kopieen", 1))
        kop.pack(side="left")
        ttk.Label(kb, text="  Naam van deze printer:").pack(side="left")
        bnaam = ttk.Entry(kb, width=12)
        bnaam.insert(0, self.cfg.get("bon_naam", ""))
        bnaam.pack(side="left")

        def nieuw_cfg():
            sleutel_ind = next((k for k, t in kraam_bon.INDELINGEN if t == ind.get()), "beide")
            try:
                n = max(1, min(5, int(kop.get())))
            except ValueError:
                n = 1
            c = dict(self.cfg)
            c.update({"url": velden["url"].get().strip(), "sleutel": velden["sleutel"].get().strip(), "printer": pr.get().strip(), "kraam_indeling": sleutel_ind, "kraam_kopieen": n, "bon_naam": bnaam.get().strip()[:30]})
            return c

        def test_verbinding():
            c = nieuw_cfg()
            try:
                d = label_api.haal(c["url"], c["sleutel"])
                self.mb.showinfo("Verbinding", "Verbinding werkt. De sleutel wordt geaccepteerd (%s)." % label_core.meervoud(len(d.get("dates", [])), "dag met bestellingen", "dagen met bestellingen"), parent=w)
            except label_api.ApiFout as e:
                self.mb.showerror("Verbinding", str(e), parent=w)

        def opslaan():
            self.cfg = nieuw_cfg()
            label_config.bewaar(self.cfg)
            w.destroy()
            self.ververs()
            if self.poller:
                self.kraam_start()  # nieuwe instellingen meteen gebruiken
        bt = ttk.Frame(f)
        bt.grid(row=5, column=1, sticky="e", pady=10)
        ttk.Button(bt, text="Verbinding testen", command=test_verbinding).pack(side="left", padx=6)
        ttk.Button(bt, text="Opslaan", command=opslaan).pack(side="left")

    def start(self):
        self.root.mainloop()


def main(argv=None):
    p = argparse.ArgumentParser(description="Oliebollen bonprinter")
    p.add_argument("--url")
    p.add_argument("--sleutel")
    p.add_argument("--printer", help="Windows-printernaam, bijvoorbeeld 'Brother QL-570'")
    p.add_argument("--lijst-printers", action="store_true")
    p.add_argument("--logo", metavar="BESTAND", help="kies een eigen logo (PNG of JPG) voor bovenaan de labels")
    p.add_argument("--logo-weg", action="store_true", help="verwijder het eigen logo (dan geldt het logo van de site)")
    p.add_argument("--voorbeeld", metavar="BESTAND.PNG")
    p.add_argument("--testlabel", action="store_true")
    p.add_argument("--testbon", action="store_true", help="druk een voorbeeldbon van de kraam af")
    p.add_argument("--dag", metavar="JJJJ-MM-DD")
    p.add_argument("--een-voor-een", action="store_true", help="na elk label wachten op Enter, zodat u het meteen op de zak plakt")
    p.add_argument("--bestelling", type=int)
    p.add_argument("--zoek", metavar="TEKST", help="zoek op nummer, naam of telefoon en druk alle gevonden bestellingen af")
    p.add_argument("--naar-map", metavar="MAP", help="sla de labels op als PNG in plaats van te printen")
    a = p.parse_args(argv)
    if any([a.lijst_printers, a.voorbeeld, a.testlabel, a.testbon, a.dag, a.bestelling, a.zoek, a.logo, a.logo_weg]):
        return cli(a)
    Venster().start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
