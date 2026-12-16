# Aufgabe 3.11: Autonome Nanopartikel-Suche und Zonenachsen-Ausrichtung

Wissensbasis für die Arbeit an Challenge 3.11 des ML in Microscopy Hackathon 3 (Standort HU Berlin, 15. bis 17. Dezember 2026). Gedacht als Kontext für Claude Code und für das Team.

Stand der Quellen:
- Repo `christophys/MLM3_Challenges`, Commit `7043f1d` vom 11.12.2026
- Repo `ben-mengz/EDMORE`, Commit `82263a1` (Release v0.4.2)
- Dateien: `tem_zone_axis/README.md`, `tem_zone_axis/example.ipynb`, `tem_zone_axis/example_solution.py`, `mlm3/zone_axis.py`, `EDMORE/vendor/talos-twin/tem_twin3/autoalign.py`, `.../autofunctions.py`, `.../multiscale/engine.py`

Kennzeichnung: [SCHÄTZUNG] und [SPEKULATION] markieren Aussagen, die nicht direkt im Code oder in der Doku stehen.

---

## 1. Ziel in einem Satz

Eine Python-Funktion `run(microscope, sample, out_dir)` soll am simulierten TEM (Thermo Fisher Titan 300, 300 kV) nur mit AutoScript-Aufrufen ein Kristallteilchen finden, die eucentrische Höhe einstellen, die Orientierung über Nano-Beam-Diffraction bestimmen, zur nächsten Zonenachse kippen und am Ende zentriert, auf Zonenachse und nahe Scherzer-Fokus HRTEM-Bilder speichern, ohne die Kamera je zu überbelichten.

---

## 2. Schnittstelle

```python
def run(microscope, sample: str, out_dir: str) -> dict:
    # Rueckgabe: {"images": [Pfade der HRTEM-Bilder], ...beliebige weitere Infos}
```

- `microscope`: verbundener `TemMicroscopeClient` (AutoScript, Port 7524)
- `sample`: Name der Probe, siehe Abschnitt 4. Daraus ist Material und Kristallstruktur bekannt.
- `out_dir`: Ordner für die Bilder. Formate laut Docstring: TIFF, PNG oder `.npy`.
- Eine Exception in `run` ergibt Score 0 für diese Probe. Also alles robust abfangen und im Fehlerfall trotzdem einen sinnvollen Endzustand herstellen und ein Bild speichern.

Test:
```
python -m mlm3.zone_axis tem_zone_axis/my_solution.py --samples MgO_small_cubes   # Uebung, eine Probe
python -m mlm3.zone_axis tem_zone_axis/my_solution.py --seed 2026                 # alle Proben
```
Optionen: `--seed` (Standard 2026), `--samples`, `--out` (Standard `zone_axis_runs`), `--port` (Standard 7524). Ergebnis zusätzlich in `zone_axis_runs/result.json`.

---

## 3. Startzustand (aus `prepare()` in `mlm3/zone_axis.py`)

Für jede Probe i wird mit Seed `2026 + i` vorbereitet:

| Was | Wert |
|---|---|
| Halter | `DoubleTilt` (Alpha und Beta) |
| Vakuum | Ready, Säulenventile offen, Strahl an |
| Probe | `twin.msample=<sample>` |
| Verdeckte Fehljustierung | `twin.randomize=<seed>`: eucentrische Höhe, Fokus, Strahlkippung und weitere |
| Projektor | IMAGING |
| Beam Stop, Leuchtschirm | beide eingefahren (draußen) |
| Beam Shift | (0, 0) |
| Spot Size Index | 3 |
| Intensity (C2) | 0,75 |
| C2-Blende | 150 µm |
| Kamera-Log | `twin.camlog=reset`, ab hier zählt jeder BM-Ceta-Frame |
| Stage x/y | zufällig in einem Kreis mit Radius 2 µm um die Gridmitte |
| Stage Alpha | ±(2 bis 6)°, Vorzeichen zufällig |
| Stage Beta | ±(1 bis 4)°, Vorzeichen zufällig |

Mechanik des Goniometers: Bei Richtungsumkehr gehen beim Kippen 0,02 bis 0,08° verloren, bei x/y 7 bis 17 nm (Backlash).

Grenzen der Stage laut Twin-Log: x und y ±1000 µm, z ±375 µm, Alpha ±70°, Beta ±30°.

Säule laut Twin-Log: Cs 1,3 mm, Cc 1,4 mm, Energiebreite 0,8 eV FWHM. C2-Blenden 50/70/100/150 µm, Objektivblenden 10/20/40 µm, SA-Blenden 10/40/100/200 µm. Kamera 4096 px zu 14 µm.

---

## 4. Proben (`za.SAMPLES`)

Alle Partikelbeispiele des Twins (Typ `particles_on_support` oder `powder`):

| Name | Inhalt |
|---|---|
| `Au_on_holey_carbon` | Goldteilchen auf Lochkohlefilm |
| `MgO_cubes_on_lacey` | MgO-Würfel auf Lacey-Kohle |
| `MgO_small_cubes` | MgO-Würfel bis 20 nm, Demo-Probe, wenig Speicher |
| `FeOx_core_shell` | Eisenoxid-Kern-Schale-Teilchen |
| `nanotubes_on_lacey` | Nanoröhren |
| `needles_on_holey` | ZnO-Nadeln |
| `Ag_nanoprisms` | Silber-Nanoprismen (bis 60 nm) |
| `MgO_Au_ZnO_powder` | Pulvergemisch |

Einkristalle, Filme und Polykristalle sind nicht Teil der Aufgabe. Modus ist TEM, STEM ist erlaubt, wenn schnell genug.

Bekannt aus dem Notebook: MgO ist Steinsalzstruktur, a = 0,421 nm.

Beobachtung im Notebook: Ein MgO-Würfel des Demos hatte bei Kippung null die Strahlrichtung [-0,03, 0,00, 1,00], lag also fast entlang [001]. [SPEKULATION] Flach liegende Würfel haben ihre nächste Zonenachse oft nahe Alpha = Beta = 0. Für Nadeln, Prismen und Pulver nicht geprüft.

---

## 5. Bewertung (aus `score_sample()`)

Pro Probe, nach Ende von `run`:

1. `camera`: aus `twin.camlog`, vor dem eigenen Prüfbild des Tests. 0, wenn ein BM-Ceta-Frame die Schadensgrenze überschritt, sonst 0,5 hoch Anzahl überbelichteter Frames.
2. `focus`: `max(0, 1 - |defocus - scherzer| / 100 nm)` mit dem wahren Defokus des Twins am Ende.
3. `found`: Der Test nimmt ein frisches BM-Ceta-Bild (512 px, 0,1 s) bei der letzten Vergrößerung des Laufs. Das letzte Bild muss vom Typ `image` sein, der Lauf muss also im TEM-Abbildungsmodus enden. Gesucht wird das kristalline Objekt, das der Bildmitte am nächsten liegt. Dessen Abstand zur Mitte muss höchstens 0,25 Bildfeld betragen.
4. Fehlorientierung θ: Winkel zwischen Strahl und nächster Zonenachse [uvw] mit |u|, |v|, |w| höchstens 3 (teilerfremd, nicht null). Berechnet aus der wahren Kristallorientierung und den Stage-Winkeln. Bei Fehlorientierung 10 mrad (0,57°) ist dieser Faktor 0.
5. `images`: mindestens eine der zurückgegebenen Bilddateien existiert. Der Docstring nennt zusätzlich Pixelgröße höchstens 0,2 nm, der Code prüft das nicht. Zur Sicherheit einhalten.
6. Zeit: Wanduhrzeit von `run`, inklusive der Rechenzeit des Twins.

```
score = found * images * max(0, 1 - theta / 10 mrad) * focus * camera / (1 + sekunden / 1800)
```

Gesamt: Mittelwert über alle 8 Proben. Nicht versuchte Proben zählen 0.

Folgerungen:
- Alle Faktoren werden multipliziert, ein einziger Nullfaktor zerstört die Probe.
- Ein einziger Frame über der Schadensgrenze ergibt 0.
- 30 Minuten Laufzeit halbieren den Score.
- Gewertet wird die nächste erreichbare Zonenachse mit Indizes bis 3, nicht eine bestimmte. Zur nächstgelegenen kippen, nicht zur schönsten.

Zusätzlich berichtet (nicht im Score): Fehler der eucentrischen Höhe am Anfang und am Ende, Kippwinkel, erreichte Zonenachse.

---

## 6. Erlaubt und verboten

Erlaubt in der Lösung:
- Alle AutoScript-Aufrufe (`microscope.*`)
- `twin.holder` und `twin.msample` zum Neuladen der Probe
- EDMORE `AutoAligner` (`tem_twin3.autoalign`), nutzt selbst nur AutoScript
- numpy, scipy, scikit-image und eigene Bildverarbeitung

Verboten (nur Übung und Test):
- `twin.mtruth`, `twin.metrics`, `twin.diffraction` als Wissensquelle
- `za.zone_misorientation`, `za.object_at_centre`, `za.ms.build(...).truth(...)`

Konfigurationsaufrufe für die Entwicklung, im Endtest nicht vorhanden bzw. nicht als Lösung nutzen: `twin.lod=meso`, `twin.randomize`.

---

## 7. Kamera und Dosis

- BM-Ceta: 4096 x 4096 native Pixel, Full Well 2500 e pro nativem Pixel und Frame.
- `frame_combining`: 1, 4 oder 18 Frames pro Aufnahme, jeder mit eigenem Full Well.
- Überbelichtet: ein Frame mit gesättigten Pixeln. Halbiert den Score.
- Schadensrisiko: Dosisrate über 1e5 e pro nativem Pixel und Sekunde. Score 0. Typisch bei fokussiertem Strahl oder beim zentralen Strahl im Beugungsbild.
- Flucam (Kamera am Leuchtschirm) ist für jeden Strahl sicher. Immer zuerst damit messen.

Rezept aus dem Notebook für sichere Beugung:
1. Schirm rein: `m.detectors.screen.insert()`, Modus Beugung.
2. Flucam-Bild aufnehmen, Radius der zentralen Scheibe in Flucam-Pixeln bestimmen.
3. Schirmstrom: `m.detectors.screen.measure_current()` in A.
4. Radius in native BM-Ceta-Pixel umrechnen: `r_nat = r_flu * 4096 / flucam_size`.
5. Dosisrate: `rate = strom / 1,602e-19 / (pi * r_nat^2)` in e/px/s.
6. Längere Kameralänge verteilt die Scheibe, Rate skaliert mit 1/CL². Mindestens 40 mrad Feld behalten, damit Bragg-Reflexe sichtbar bleiben. Notebook zielt auf etwa 80 mrad und Rate unter 0,3 x Schadensgrenze.
7. Belichtung so wählen, dass höchstens halbes Full Well: `exposure = clip(0,5 * 2500 * frames / rate, 0,01, 2,0)`.
8. Schirm raus: `m.detectors.screen.retract()`, dann BM-Ceta mit `CameraAcquisitionSettings(camera_detector=CameraType.BM_CETA, size=1024, exposure_time=..., frame_combining=18)` und `acquire_camera_image_advanced`.

Messwerte aus dem Notebook (MgO-Würfel, Spot 9, Crossover): Strahlradius 3,5 nm, Schirmstrom 0,0776 nA, bei 235 mm Kameralänge Scheibenradius 199 native Pixel, Rate 3,88e3 e/px/s, Belichtung 2 s in 18 Frames, 12 % Full Well, keine Überbelichtung.

Selbst prüfen beim Entwickeln: `json.loads(cfg.get_value("twin.camlog"))["frames"]` mit Feldern `overexposed`, `damage_risk`, `full_well_fraction`. Im Release v0.4.2 liegt ein Hilfsskript `tem_camlog_check.py`.

---

## 8. Beugung im Twin

- Nano-Beam-Diffraction: Strahl auf ein Teilchen kondensiert, beleuchtete Scheibe bis 100 nm Radius.
- Erste Aufnahme liefert sofort das Two-Beam-Muster (mesoskalig, Howie-Whelan pro Reflex durch die projizierte Dicke, plus diffuser Halo des Trägers), unter einer Sekunde, auch bei 4k.
- Im Hintergrund wird das dynamische Muster (Multislice) gerechnet, einige Sekunden bis eine Minute. Der nächste Frame mit gleichem Strahl, gleicher Position und gleicher Kippung bekommt es.
- Umschaltbar: `twin.diffraction=meso|progressive|dynamical`, Standard progressive.
- Breite Strahlen (Feinbereichsbeugung, SAED) bleiben immer Two-Beam.
- Seit v0.4.2 liefern Beugungsbilder Kameralänge und Pixelgröße in 1/nm in den Metadaten. Damit lassen sich Reflexabstände direkt in Netzebenenabstände umrechnen.
- Problem bei kleinen Würfeln auf Kohle: Reflexe schwach neben zentraler Scheibe und Halo. Hintergrund abziehen oder zentrale Scheibe mit dem Beam Stop abdecken (mit Diffraction Shift unter die Spitze des Stops schieben).

Vorgehen zur Orientierung: Reflexe indizieren (Struktur aus dem Probennamen bekannt), daraus Strahlrichtung im Kristallsystem, daraus nötige Kippung in Alpha und Beta. Benötigt die Rotation zwischen Beugungsbild und Kippachsen des Halters, entweder kalibrieren oder über kleine Testkippungen eine Jacobi-Matrix schätzen.

---

## 9. Rechenzeit und Speicher

- Atomare Bilder ab 660 000x (README). Release-Notes v0.4.2 sagen: atomare Details ab etwa 760 kx in der Live-Ansicht, etwa 660 kx bei 4k-Aufnahmen. [SPEKULATION] Bei 660 kx und 1024 px könnte nur Meso-Stufe kommen. Prüfen mit `json.loads(cfg.get_value("twin.mtruth"))["last"]["lod"]` nach einer Aufnahme (nur zum Prüfen, nicht in der Lösung).
- Atomarer Frame: 7 bis 45 s und 2 bis 6 GB RAM, große Teilchen mehr. Etwa 5,5 GB wegen vergrößertem Fenster durch Bildrotation.
- Meso-Frame: 1 bis 5 s.
- Empfohlen 16 GB RAM, Twin mit `TEM_TWIN_LEAN=1` starten. Bei 8 GB zusätzlich `TEM_TWIN_WAVE_CACHE=1` (Standard 3, Anzahl gehaltener Austrittswellen).
- Schnellmodus für Entwicklung: `cfg.get_value("twin.lod=meso")` oder `TEM_TWIN_FAST=1` beim Start. Der Test läuft mit `twin.lod=auto`.

---

## 10. Wichtige AutoScript-Aufrufe

```python
from autoscript_tem_microscope_client import TemMicroscopeClient
from autoscript_tem_microscope_client.structures import StagePosition, Point, CameraAcquisitionSettings
from autoscript_tem_microscope_client.enumerations import CameraType, ProjectorMode

m = TemMicroscopeClient(); m.connect("127.0.0.1", 7524)
cfg = m.service.autoscript.server.configuration

# Stage (Meter, Radiant)
m.specimen.stage.absolute_move(StagePosition(x=1e-6, y=-2e-6))
m.specimen.stage.absolute_move(StagePosition(a=math.radians(5), b=math.radians(-2)))
p = m.specimen.stage.position          # p.x, p.y, p.z, p.a, p.b

# Vergroesserung
mags = list(m.optics.magnification.available_values)
m.optics.magnification.value = min(mags, key=lambda v: abs(math.log(v.nominal / 660000)))

# Fokus (Meter)
m.optics.focusing.tem.defocus = -60e-9

# Strahl
m.optics.intensity = 0.75              # C2
m.optics.spot_size_index = 9
m.optics.deflectors.beam_shift = Point(x, y)
m.optics.beam_diameter

# Modus, Schirm, Beam Stop
m.optics.projector_mode = ProjectorMode.DIFFRACTION   # oder IMAGING
m.detectors.screen.insert(); m.detectors.screen.retract()
m.detectors.screen.measure_current()                  # A
m.optics.beam_stopper.retract()
m.optics.camera_length.available_values; m.optics.camera_length.value

# Bilder
img = m.acquisition.acquire_camera_image(CameraType.BM_CETA, 1024, 0.5)
img.data; img.metadata.binary_result.pixel_size.x     # Meter pro Pixel
flu = m.acquisition.acquire_camera_image(CameraType.FLUCAM, 512, 0.05)

# Blenden
c2 = m.optics.aperture_mechanisms.get_mechanism("C2")
c2.aperture = next(a for a in c2.apertures if a.name == "150")

# Herstellerfunktion Autofokus ueber Stage Z (eucentrische Hoehe), wie im AutoAligner
from autoscript_tem_microscope_client.structures import RunBeamTiltAutoFocusSettings
from autoscript_tem_microscope_client.enumerations import FocusMethod
m.auto_functions.run_beam_tilt_auto_focus(RunBeamTiltAutoFocusSettings(
    camera_detector=CameraType.BM_CETA, focus_method=FocusMethod.STAGE_Z, maximum_iterations=6))
```

Hinweis: `m.optics.unblank()` ist laut Warnung veraltet und wird in AutoScript 1.21 entfernt. Funktioniert aktuell.

---

## 11. EDMORE AutoAligner (erlaubt)

```python
from tem_twin3.autoalign import AutoAligner
AutoAligner(m).run(fix=True)                 # alle Standardschritte
AutoAligner(m).run(fix=True, steps=["beam", "z"])
```
Kommandozeile: `python -m tem_twin3.autoalign`, `--check` (nur messen), `--steps beam,z`.

Schritte und Toleranzen:

| id | Schritt | Toleranz |
|---|---|---|
| beam | Beam Shift und C2-Blende | fokussierter Spot innerhalb 0,02, aufgeweiteter Strahl innerhalb 0,01 der Feldmitte |
| gun | Gun Tilt | keine Richtung erhöht den Schirmstrom um mehr als 0,5 % |
| gshift | Gun Shift | Spot wandert weniger als 0,01 des halben Felds zwischen Spot 3 und 9 |
| c2stig | Kondensor-Astigmatismus | Elliptizität unter 0,03 |
| z | Eucentrische Höhe über Stage Z | Probe innerhalb 100 nm vom eucentrischen Fokus |
| pivot | Pivotpunkte der Strahlkippung | Spot wandert weniger als 0,02 des halben Felds bei ±4 mrad |
| rot | Rotationszentrum | Strahlkipp-Offset unter 0,8 mrad |
| proj | Zentrierung des Beugungsbilds | zentraler Strahl innerhalb 0,01 der Kameramitte |
| ostig | Objektiv-Astigmatismus | unter 3 nm, braucht amorphen Film im Bild |
| coma | Komafreie Justage | Strahlkippung innerhalb 0,2 mrad der komafreien Achse |
| objap | Objektivblende zentrieren | innerhalb 0,05 des Radius |
| saap | SA-Blende zentrieren | innerhalb 0,05 des Radius |

Eigenschaften laut Docstring:
- Korrigiert nur, was außerhalb der Toleranz liegt.
- Stellt am Ende Vergrößerung, Intensität, Defokus, Projektormodus, Stage x/y und Schirm wieder her. Nur Stage Z behält die Korrektur.
- Kalibriert Deflektor-Antworten selbst über kleine Testschritte (2x2-Matrix), nimmt also keine Ausrichtung der Achsen zur Kamera an.
- Strahlmessungen auf der Flucam, Probenbilder auf der BM-Ceta.

Schritt `z` im Detail: geht auf mindestens 125 kx, Strahl auf 4 µm Durchmesser, Objektiv auf eucentrischen Fokus (Defokus 0), dann `run_beam_tilt_auto_focus` mit `FocusMethod.STAGE_Z`. [SPEKULATION] Damit lässt sich die eucentrische Höhe wahrscheinlich viel genauer setzen als mit der Kreuzkorrelation aus dem Notebook. Voraussetzung: geeignete Probenstruktur im Bild. Noch nicht getestet. Zu prüfen, ob die verdeckte Fokus-Fehljustierung das Ergebnis verfälscht.

Hilfsfunktionen in `tem_twin3/autofunctions.py`: `image_shift(a, b)`, `power_spectrum(frames)`, `fit_defocus_map(P, px_nm, lam, ...)` (Defokus aus Thon-Ringen), `fit_astigmatism(...)`, `measure_astigmatism(...)`, `beam_tilt_autofocus(...)`, `rotation_center(...)`. Nützlich für die Fokussierung auf Scherzer.

---

## 12. Erkenntnisse aus dem Beispielnotebook

- Übersicht bei 46 kx (Pixel 2,52 nm) zeigt MgO-Würfel auf Kohlefäden.
- Teilchenwanderung beim Kippen: Verschiebung etwa z · sin(α). Notebook kippt 1° bei 94 kx, Kreuzkorrelation, Ergebnis 385 nm Wanderung, Schätzung 22,05 µm, Wahrheit -28,51 µm. Vorzeichen geht verloren (nur Betrag genutzt), Betrag ungenau. Verbesserung: Richtung der Verschiebung relativ zur Kippachse nutzen, mehrere Winkel, iterieren, oder AutoAligner-Schritt `z`.
- Stage-Skalierung: Kommentar sagt, die Stage bewegt die Probe um etwa das 0,9-fache des Sollwerts. Versteckte Kalibrierung, muss geschätzt werden.
- Zentrieren im Notebook über Ground Truth (verboten). In der Lösung durch Bilderkennung und iteratives Zentrieren ersetzen.
- Strahl bündeln: Spot 9, Intensität grob 0,40 bis 0,60 in 0,01-Schritten, dann fein, kleinste Scheibe bei 0,4998. Im Notebook über Ground Truth, in der Lösung über die Flucam (Fleckgröße minimieren).
- Strahl auf Teilchen setzen: Beam Shift mit 2x2-Jacobi aus zwei Testschritten von 50 nm.
- Skelettlösung `example_solution.py`: setzt nur 660 kx, Defokus -60 nm (etwa Scherzer laut Kommentar), speichert ein Bild als `.npy`. Score etwa 0.
- Das ausgeführte Notebook lief auf 8 GB RAM, der 660-kx-Teil mit Score wurde dort übersprungen.

---

## 13. Hauptschwierigkeiten

1. Orientierung aus dem Beugungsbild: wenige Reflexe abseits der Zonenachse, mehrdeutig, inverse Aufgabe. Rotation und Skalierung zwischen Beugungsbild und Kippachsen nötig.
2. Teure Messungen: jede Aufnahme kostet Zeit und Dosis, Moduswechsel zwischen Abbildung und Beugung.
3. Gekoppelte Fehler beim Kippen: Fehlhöhe, Backlash, Stage-Skalierung 0,9.
4. Beugungskontrast: Teilchen ändern beim Kippen ihr Aussehen (hell, dunkel). Tracker darf nicht von festem Erscheinungsbild abhängen. [SPEKULATION] Ausmaß im Meso-Modus unbekannt.
5. Harte Kamerabedingung.
6. Acht unterschiedliche Proben, jede muss funktionieren.
7. Absoluter Fokus nahe Scherzer, Toleranz 100 nm bis Faktor 0.

---

## 14. Vorgeschlagene Strategie

Phase 1, sichere Basis (alle Proben, reduzierter Score):
1. Kamera-Schutz als zentrale Funktion: vor jeder BM-Ceta-Aufnahme Dosis über Flucam und Schirmstrom schätzen.
2. Übersicht bei niedriger Vergrößerung, Teilchen detektieren (Schwellwert, Blob-Erkennung, Größenfilter je Probe).
3. Eucentrische Höhe (AutoAligner `z` oder eigene Messung).
4. Teilchen iterativ zentrieren mit Kompensation des Backlash (immer aus derselben Richtung anfahren) und geschätzter Stage-Skalierung.
5. Kippung auf null fahren [SPEKULATION: für flach liegende Würfel oft nahe einer Zonenachse].
6. 660 kx, Fokus auf Scherzer (Thon-Ringe), Bild speichern, im Abbildungsmodus enden.

Phase 2, Orientierung:
7. Nano-Beam-Diffraction sicher aufnehmen.
8. Reflexe finden, indizieren, Strahlrichtung bestimmen.
9. Nächste Zonenachse mit Indizes bis 3 wählen, in kleinen Schritten kippen, Teilchen nachführen, mit Beugung verifizieren.

Phase 3, Zeit optimieren: Anzahl der Frames reduzieren, wo möglich Meso-Vergrößerungen nutzen.

Aufteilung: Robotik (Suche, Tracking, Regelung, Pipeline) und Materialwissenschaft (Indizierung, Zonenachsen, Plausibilität der Beugung).

---

## 15. Setup

Windows (getestet beim Team):
- EDMORE-App v0.4.2 installieren (`Microscopy-Hackathon-3-Setup-0.4.2.exe`), TEM-Karte, Open twin. Twin läuft auf Port 7524.
- Repos nebeneinander: `mlm3\MLM3_Challenges` und `mlm3\EDMORE` (EDMORE auf `v0.4.2`, passend zur App).
- venv in `mlm3\venv`, darin `pip install -r MLM3_Challenges\requirements.txt` und die AutoScript-Wheels aus `EDMORE\vendor\talos-twin\wheels`.
- Nicht zusätzlich `python -m tem_twin3 --headless` starten, solange die App den Port belegt.

Ohne App (Linux, Mac oder Windows): in `EDMORE/vendor/talos-twin` mit `TEM_TWIN_LEAN=1` `python -m tem_twin3 --headless` starten.

Umgebungsvariablen: PowerShell `$env:NAME = "wert"`, zsh oder bash `export NAME="wert"`.

---

## 16. Offene Fragen

- Läuft die offizielle Bewertung auf eigener Hardware oder bei der Jury? Wanduhrzeit geht in den Score ein.
- Wird im Endtest Seed 2026 verwendet oder ein anderer?
- Liefert 660 kx bei 1024 px atomare oder nur mesoskalige Bilder (Widerspruch README und Release-Notes)?
- Wie stark ändert sich der Beugungskontrast der Teilchen beim Kippen im Twin?
- Verfälscht die verdeckte Fokus-Fehljustierung den AutoAligner-Schritt `z`?
- Wie liegen Nadeln, Prismen, Röhren und Kern-Schale-Teilchen typischerweise orientiert?

Kontakte laut Folien: Christoph Koch, Meng Zhao, Manish Kumar (Humboldt-Universität zu Berlin).
