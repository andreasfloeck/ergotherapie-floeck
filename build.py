#!/usr/bin/env python3
"""Baut die Website Ergotherapie Flöck nach dist/.

1. Bilder: Originale werden bei Bedarf von der alten Website nach source-images/ geladen
   und als WebP in mehreren Breiten (plus JPG für Social-Media-Vorschau) nach dist/img/ geschrieben.
2. Seiten: Alle Texte stehen unten im Abschnitt INHALTE und werden in HTML-Seiten umgewandelt.

Umgebungsvariablen: SITE_URL (z. B. https://www.ergotherapie-floeck.at), BASE_PATH (z. B. /repo-name
bei GitHub-Pages-Projektseiten ohne eigene Domain, sonst leer lassen).
"""
import datetime, html, json, os, re, shutil, sys, urllib.request
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("Pillow fehlt: pip install pillow")

ROOT = Path(__file__).parent
SRC, DIST = ROOT / "source-images", ROOT / "dist"
SITE_URL = (os.environ.get("SITE_URL") or "https://www.ergotherapie-floeck.at").rstrip("/")
BASE = (os.environ.get("BASE_PATH") or "").rstrip("/")
ORIGIN = "https://www.ergotherapie-floeck.at/wp-content/uploads/"
NAME, TEL, TEL_HREF, MAIL = "Ergotherapie Flöck", "+43 676 7829260", "+436767829260", "termin@ergotherapie-floeck.at"
TODAY = datetime.date.today()
esc = lambda s: html.escape(s, quote=True)
u = lambda p="": f"{BASE}/{p}"

# ---------------------------------------------------------------- BILDER
# key: (Originaldatei, neuer Dateiname, Alt-Text)
IMAGES = {
    "veronika": ("Ergotherapeutin-Veronika-Floeck.jpg", "veronika-floeck", "Ergotherapeutin Veronika Flöck"),
    "feinmotorik": ("ergotherapie-erhart-feinmotoriktraining.jpg", "feinmotoriktraining", "Feinmotoriktraining Ergotherapie Flöck"),
    "sensib": ("ergotherapie-erhart-sensibilitaetstraining.jpg", "sensibilitaetstraining", "Sensibilitätstraining Ergotherapie Flöck"),
    "schiene": ("ergotherapie-erhart-schienenversorgung.jpg", "schienenbehandlung-statisch", "Schienenbehandlung Ergotherapie Flöck"),
    "schiene2": ("ergotherapie-erhart-schienenversorgung3.jpg", "schienenbehandlung-dynamisch", "Schienenversorgung Ergotherapie Flöck"),
    "taping": ("ergotherapie-erhart-medical-taping-concept.jpg", "medical-taping-concept", "Medical Taping Concept Ergotherapie Flöck"),
    "kraft": ("ergotherapie-erhart-muskelkraeftigung.jpg", "muskelkraeftigung", "Muskelkräftigung Ergotherapie Flöck"),
    "koord": ("ergotherapie-erhart-koordinationstraining.jpg", "koordinationstraining", "Koordinationstraining Ergotherapie Flöck"),
    "manuell": ("ergotherapie-erhart-manuelle-therapie.jpg", "manuelle-therapie", "Manuelle Therapie Ergotherapie Flöck"),
    "p_liege2": ("Ergotherapie-Praxis-Absam-Tirol-Liege-2.jpg", "praxis-therapieraum", "Therapieraum der Ergotherapie Praxis in Absam in Tirol"),
    "p_empfang": ("Ergotherapie-Praxis-Absam-Tirol-Empfangsbereich.jpg", "praxis-empfangsbereich", "Empfangsbereich der Ergotherapie Praxis in Absam in Tirol"),
    "p_liege": ("Ergotherapie-Praxis-Absam-Tirol-Liege.jpg", "praxis-behandlungsliege", "Behandlungsliege in der Ergotherapie Praxis in Absam in Tirol"),
    "p_warte": ("Ergotherapie-Praxis-Absam-Tirol-Warteraum.jpg", "praxis-warteraum", "Warteraum der Ergotherapie Praxis in Absam in Tirol"),
    "p_training": ("Ergotherapie-Praxis-Absam-Tirol-Trainingsraum.jpg", "praxis-trainingsraum", "Trainingsraum der Ergotherapie Praxis in Absam in Tirol"),
}
ICON = "cropped-cropped-ball-270x270.png"
NOCAP = {"veronika"}
WIDTHS = (400, 800, 1200)
META = {}


def fetch(fn):
    p = SRC / fn
    if not p.exists():
        SRC.mkdir(exist_ok=True)
        print("lade", fn)
        try:
            req = urllib.request.Request(ORIGIN + fn, headers={"User-Agent": "Mozilla/5.0"})
            p.write_bytes(urllib.request.urlopen(req, timeout=30).read())
        except Exception as e:
            sys.exit(f"Konnte {fn} nicht laden ({e}). Lege das Original manuell in source-images/ ab.")
    return p


def build_images():
    (DIST / "img").mkdir(parents=True)
    for key, (fn, slug, alt) in IMAGES.items():
        im = ImageOps.exif_transpose(Image.open(fetch(fn))).convert("RGB")
        sw, sh = im.size
        ws = sorted({min(w, sw) for w in WIDTHS})
        for w in ws:
            im.resize((w, round(sh * w / sw)), Image.LANCZOS).save(DIST / "img" / f"{slug}-{w}.webp", "WEBP", quality=78, method=6)
        og = im.resize((ws[-1], round(sh * ws[-1] / sw)), Image.LANCZOS)
        og.save(DIST / "img" / f"{slug}-og.jpg", "JPEG", quality=80, optimize=True, progressive=True)
        META[key] = dict(slug=slug, ws=ws, w=ws[-1], h=round(sh * ws[-1] / sw), alt=alt)
    ic = Image.open(fetch(ICON)).convert("RGBA")
    ic.resize((192, 192), Image.LANCZOS).save(DIST / "favicon.png", optimize=True)
    ic.resize((96, 96), Image.LANCZOS).save(DIST / "img" / "logo.webp", "WEBP", quality=85, method=6)


def pic(key, sizes="(min-width:40rem) 36rem, 100vw", eager=False):
    m = META[key]
    ss = ", ".join(f"{u('img/' + m['slug'] + '-' + str(w) + '.webp')} {w}w" for w in m["ws"])
    src = u(f"img/{m['slug']}-{m['ws'][len(m['ws']) // 2]}.webp")
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return f'<img src="{src}" srcset="{ss}" sizes="{sizes}" width="{m["w"]}" height="{m["h"]}" alt="{esc(m["alt"])}" {load}>'


# ---------------------------------------------------------------- INHALTE
lst = lambda items: "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"
SERV = ["taping", "schienen", "hilfsmittel", "sensib", "trigger", "narben", "oedem", "feinmotorik", "muskel", "manuelle"]
SP = "therapieangebot/"
PATH = dict(taping=SP + "medical-taping-concept", schienen=SP + "schienenbehandlung", hilfsmittel=SP + "hilfsmittelberatung-versorgung-und-training",
            sensib=SP + "sensibilitaetstraining", trigger=SP + "triggerpunktbehandlung", narben=SP + "narbenbehandlung", oedem=SP + "oedembehandlung",
            feinmotorik=SP + "feinmotoriktraining", muskel=SP + "muskelkraeftigung-und-koordinationstraining", manuelle=SP + "manuelle-therapie",
            tuina=SP + "tuina-orthopaedie")
P = PATH
VERO, PRAXIS, ERGO, ANGEBOT, WEG, PREISE = "ergotherapeutin-veronika-floeck", "praxis", "ergotherapie", "therapieangebot", "ihr-weg-zur-therapie", "ihr-weg-zur-therapie/preise"
A = lambda k, t: f'<a href="@@{k}/@@">{t}</a>'

PAGES = {}


def svc(key, nav, h1, desc, teaser, card, body, rel, title=None, cred=""):
    PAGES[PATH[key]] = dict(nav=nav, h1=h1, title=title or f"{nav} in Absam | {NAME}", desc=desc, teaser=teaser, card=card, parent=ANGEBOT,
                            body=f'<p class="lead">{teaser}</p>' + body + (f'<p class="note">{cred}</p>' if cred else ""), related=rel)


svc("taping", "Medical Taping Concept", "Medical Taping Concept",
    "Medical Taping Concept in Absam: gezielte Klebetechnik zur Schmerzlinderung mit wasserfestem, luftdurchlässigem und hautfreundlichem Tape.",
    "Das Medical Taping Concept wird im Rahmen der Schmerztherapie eingesetzt. Durch eine gezielte Klebetechnik wird Einfluss auf das Nerven- und Stoffwechselsystem genommen und somit eine Schmerzlinderung erreicht.",
    "taping", """[[taping]]<p>Das Tape besteht aus einem elastischen Baumwollgewebe, welches der Struktur der menschlichen Haut ähnelt und jegliche Bewegungen zulässt. Zudem ist das Tape wasserfest und luftdurchlässig. Die Acrylklebeschicht an der Rückseite reduziert Hautirritationen und ist somit gut verträglich.</p>
<p>Das spezielle Anbringen der Tapes beeinflusst v. a. die Muskelfunktion, unterstützt Gelenke, stimuliert das Lymphsystem und wirkt positiv auf Organe. Eine zusätzliche Lymphzirkulation wird durch das Anheben der Haut erzielt, so dass eine vermehrte Durchblutung gegeben ist und dadurch der Heilungsprozess einsetzen kann.</p>""",
    ["trigger", "manuelle", "oedem"], cred="Veronika Flöck hat sich im Medical Taping Concept weitergebildet.")

svc("schienen", "Schienenbehandlung", "Schienenbehandlung",
    "Bei Erkrankungen und Verletzungen der Hand und des Ellbogens wird die Schienenbehandlung zur Schmerzlinderung bzw. vorübergehenden Ruhigstellung angewandt.",
    "Bei der Behandlung von Erkrankungen und Verletzungen der Hand und des Ellbogens spielt die Versorgung mit Schienen eine wichtige Rolle. Dabei unterscheidet man statische (unbewegliche) und dynamische (bewegliche) Schienen.",
    "schiene2", f"""[[schiene]]<h2>Statische Schienen</h2><p>Statische Schienen oder auch Lagerungsschienen werden z. B. zur Ruhigstellung und Entlastung und zur {A(P['oedem'], 'Ödemreduktion')} und Schmerzminderung verwendet. Zudem dienen diese Schienen zur Korrektur von Muskelverkürzungen und Muskelkontrakturen (dauerhafte Verkürzung der Muskeln durch lange Ruhigstellung) und zur Verhinderung von Narbenkontrakturen (erhebliche Schrumpfung und Verhärtung).</p>
[[schiene2]]<h2>Dynamische Schienen</h2><p>Dynamische Schienen bestehen aus stabilen und beweglichen Teilen und haben die Funktion, Gelenke, Sehnen und Muskeln zu mobilisieren. Sie sollen Verklebungen und Zug auf genähte Sehnen sowie Muskelverkürzungen und Kontrakturen vermeiden.</p>""",
    ["hilfsmittel", "narben", "muskel"])

svc("hilfsmittel", "Hilfsmittelberatung, -versorgung & -training", "Hilfsmittelberatung, -versorgung und -training",
    "Hilfsmittelberatung und -training in Absam bei Bewegungseinschränkungen und Gelenkbeschwerden, um den Alltag zu erleichtern.",
    "Hilfsmittel werden dazu verwendet, Bewegungseinschränkungen oder Gelenkbeschwerden zu kompensieren. Zudem wird das Ausführen alltäglicher Handlungen und ein schmerzreduzierter Einsatz von betroffenen Körperregionen wieder ermöglicht.",
    None, """<p>Hilfsmittel können z. B. Griffverdickungen, spezielle Küchengeräte, wie Rheumamesser und Flaschenöffner, sowie Spezialscheren sein.</p>
<p>ErgotherapeutInnen orientieren sich bei der Beratung immer an den individuellen Alltagsanforderungen der PatientInnen.</p>""",
    ["schienen", "feinmotorik", "muskel"], title=f"Hilfsmittelberatung in Absam | {NAME}")

svc("sensib", "Sensibilitätstraining", "Sensibilitätstraining",
    "Im Sensibilitätstraining in Absam werden Nervenfunktionen stimuliert, um die Oberflächen- und Tiefensensibilität positiv zu verändern.",
    "Erkrankungen des zentralen Nervensystems oder auch der peripheren Nerven können die Wahrnehmung von taktilen Reizen beeinträchtigen und stören, sodass Berührungsreize fremd oder gar nicht wahrgenommen werden.",
    "sensib", """[[sensib]]<p>Im Training werden mittels verschiedener Medien Nervenfunktionen angeregt und stimuliert, um die Oberflächen- und Tiefensensibilität im Sinne einer Sensibilisierung oder Desensibilisierung positiv zu verändern.</p>""",
    ["feinmotorik", "narben", "muskel"])

svc("trigger", "Triggerpunktbehandlung", "Schmerzreduktion mittels Triggerpunktbehandlung",
    "Triggerpunktbehandlung in Absam: Lokal begrenzte Muskelverhärtungen, die massive Schmerzen oder Missempfindungen verursachen, werden reduziert.",
    "Sogenannte „myofasziale Triggerpunkte“ sind irritierbare Zonen in der Muskulatur, welche auf mechanische Reize oder Druck stark reagieren.",
    None, """<p>Triggerpunkte können aufgrund von Fehl- oder Überbelastungen, Bewegungseinschränkungen oder Ausweichbewegungen bei Verletzungen bzw. Erkrankungen des Bewegungsapparates entstehen. Diese lokal begrenzten Muskelverhärtungen können massive Schmerzen, Gefühlsstörungen oder Missempfindungen verursachen.</p>""",
    ["manuelle", "taping", "narben"], title=f"Triggerpunktbehandlung in Absam | {NAME}", cred="Veronika Flöck hat sich in der myofaszialen Triggerpunktbehandlung (IMTT) weitergebildet.")

svc("narben", "Narbenbehandlung", "Narbenbehandlung",
    "Narbenbehandlung in Absam: wichtig nach handchirurgischen Eingriffen und offenen Verletzungen, damit die Narbe nicht mit der Unterhaut verklebt.",
    "Die Narbenbehandlung ist v. a. nach handchirurgischen Maßnahmen und offenen Verletzungen sehr wichtig. Aufgrund von Verklebungen der Narbe mit der Unterhaut sind Bewegungseinschränkungen und Immobilität in den betroffenen Körperregionen möglich.",
    None, """<p>Um Verklebungen bzw. Kontrakturen einer Narbe zu verhindern, ist eine frühe Narbenbehandlung notwendig. Eine Behandlung in den ersten zwei Wochen nach einer Verletzung oder Operation, d. h. auch wenn Klammern oder Fäden noch nicht entfernt wurden, verringert eine Kontraktur erheblich.</p>""",
    ["oedem", "schienen", "manuelle"], cred="Veronika Flöck hat sich in der Narbenentstörung (inklusive Schröpfen) weitergebildet.")

svc("oedem", "Ödembehandlung", "Ödembehandlung",
    "Ödembehandlung in Absam: therapeutische Maßnahmen, um Schwellungen nach Operationen und Verletzungen zu reduzieren und zum Abklingen zu bringen.",
    "Nach Operationen bzw. bei Verletzungen sammelt sich häufig Gewebewasser im betroffenen Bereich an, welches zu Schwellungen (Ödemen) in unterschiedlichen Ausprägungen führen kann. Dadurch wird die Wundheilung beeinträchtigt, der Schmerz verstärkt und das Bewegungsausmaß eingeschränkt.",
    None, """<p>Bei der Ödembehandlung können verschiedenste therapeutische Maßnahmen ein Ödem stark reduzieren bzw. zum Abklingen bringen.</p>""",
    ["taping", "narben", "schienen"])

svc("feinmotorik", "Feinmotoriktraining", "Feinmotoriktraining",
    "Feinmotoriktraining in Absam: genau dosierte Bewegungen von Hand und Fingern, z. B. Greifen, Knöpfe schließen oder Tippen auf der Tastatur.",
    "Unter „Feinmotorik“ versteht man die genau dosierten und isolierten Bewegungen der Hand und Finger. Dazu gehören das Greifen oder Hantieren mit kleinen Gegenständen, wie z. B. mit Münzen, das Knöpfe schließen, das Arbeiten mit Tastatur oder die Küchenarbeit.",
    "feinmotorik", "[[feinmotorik]]", ["sensib", "muskel", "hilfsmittel"])

svc("muskel", "Muskelkräftigung & Koordinationstraining", "Muskelkräftigung und Koordinationstraining",
    "Muskelkräftigung und Koordinationstraining in Absam: nach mehrwöchiger Ruhigstellung in Schiene oder Gips Muskelkraft und Beweglichkeit wieder aufbauen.",
    "Lagerungen in Schienen, Gips oder Bandagen über mehrere Wochen bedingen aufgrund verringerter Bewegung und Ruhigstellung eine Minderung bzw. einen Verlust der Muskelkraft. Um diese Muskelkraft wieder aufzubauen, ist ein frühes regelmäßiges Training notwendig.",
    "kraft", """<p>Durch den gezielten Einsatz von Kräftigungsübungen und Therapiematerialien werden Muskelpartien speziell trainiert und so die Beweglichkeit und Koordination gefördert bzw. verbessert.</p>[[kraft]][[koord]]""",
    ["feinmotorik", "schienen", "manuelle"], title=f"Koordinationstraining in Absam | {NAME}")

svc("manuelle", "Manuelle Therapie", "Manuelle Therapie",
    "Manuelle Therapie in Absam: spezielle Handgrifftechniken (Traktion, Kompression, Gleiten) zur Mobilisation und Schmerzlinderung.",
    "In der Manuellen Therapie werden spezielle Handgrifftechniken (Traktion, Kompression, Gleiten) zur Mobilisation von Bewegungseinschränkungen und Schmerzlinderung angewandt.",
    "manuell", """<p>Eine Druckminderung im Gelenk wird durch die Traktion bzw. Kompression hervorgerufen, dadurch wird eine Entlastung der Gelenkkapsel und der umliegenden Bänder und somit eine Schmerzreduktion ermöglicht.</p>
<p>Eine Bewegungserleichterung und Verbesserung des Gelenkspiels wird durch das Gleiten erzielt.</p>[[manuell]]""",
    ["trigger", "taping", "muskel"], cred="Veronika Flöck ist weitergebildet in Manueller Therapie für Schulter, Unterarm, Ellbogen, Hand, Finger und Daumen.")

PAGES[P["tuina"]] = dict(nav="Tuina Orthopädie", h1="Tuina Orthopädie", title=f"Tuina Orthopädie | {NAME}", desc="Tuina Orthopädie bei Ergotherapie Flöck in Absam.",
                         teaser="Tuina Orthopädie gehört zu den Weiterbildungen von Veronika Flöck.", parent=ANGEBOT, noindex=True,
                         body="<p>Die Seite ist in Bearbeitung.</p>", related=["manuelle", "trigger", "taping"])

FAQ_ANGEBOT = [
    ("Welche Therapien bietet Ergotherapie Flöck in Absam an?",
     "<p>Das Therapieangebot umfasst " + ", ".join(A(P[k], PAGES[P[k]]["nav"]) for k in SERV[:-1]) + f" und {A(P['manuelle'], 'Manuelle Therapie')}.</p>"),
    ("Bei welchen Beschwerden hilft Ergotherapie?",
     f'<p>Ergotherapie hilft bei angeborenen, traumatischen und degenerativen Erkrankungen der oberen Extremität und der Wirbelsäule, z. B. bei Karpaltunnelsyndrom, „Tennis- oder Golferellenbogen“, Frozen-Shoulder, Impingement-Syndrom oder nach Knochenbrüchen. Mehr dazu unter {A(ERGO, "Ergotherapie – Was ist das?")}.</p>'),
    ("Wie funktioniert das Medical Taping Concept?",
     f"<p>Durch eine gezielte Klebetechnik wird Einfluss auf das Nerven- und Stoffwechselsystem genommen und so eine Schmerzlinderung erreicht. Das Tape ist wasserfest, luftdurchlässig und gut hautverträglich. {A(P['taping'], 'Mehr zum Medical Taping Concept')}.</p>"),
    ("Wann sollte die Narbenbehandlung beginnen?",
     f"<p>So früh wie möglich: Eine Behandlung in den ersten zwei Wochen nach einer Verletzung oder Operation, auch wenn Klammern oder Fäden noch nicht entfernt wurden, verringert eine Kontraktur erheblich. {A(P['narben'], 'Mehr zur Narbenbehandlung')}.</p>"),
    ("Welche Arten von Schienen gibt es?",
     f"<p>Man unterscheidet statische (unbewegliche) Schienen, z. B. zur Ruhigstellung, Entlastung und Schmerzminderung, und dynamische (bewegliche) Schienen, die Gelenke, Sehnen und Muskeln mobilisieren. {A(P['schienen'], 'Mehr zur Schienenbehandlung')}.</p>"),
    ("Was sind myofasziale Triggerpunkte?",
     f"<p>Triggerpunkte sind irritierbare, lokal begrenzte Zonen in der Muskulatur, die auf mechanische Reize oder Druck stark reagieren und Schmerzen oder Missempfindungen verursachen können. {A(P['trigger'], 'Mehr zur Triggerpunktbehandlung')}.</p>"),
    ("Brauche ich für die Therapie eine ärztliche Verordnung?",
     f"<p>Für ärztlich verordnete Ergotherapie bringen Sie zum ersten Termin eine Verordnung Ihres Fach- bzw. Hausarztes mit. Im Rahmen einer Gesundheitsprävention (z. B. Massagen) können Sie auch als SelbstzahlerIn kommen. Details finden Sie unter {A(WEG, 'Ihr Weg zur Therapie')}.</p>"),
    ("Was kostet eine Therapieeinheit?",
     f"<p>Für ärztlich verordnete Ergotherapie kosten 30 Minuten € 47,–, 45 Minuten € 70,– und 60 Minuten € 94,–. Sonstige Behandlungen, wie z. B. Schienen, werden separat verrechnet. Alle Infos auf der Seite {A(PREISE, 'Preise')}.</p>"),
]
FAQ_PRAXIS = [
    ("Wo befindet sich die Ergotherapie Praxis?", "<p>Die Praxis befindet sich in der Salzbergstraße 13a, 6067 Absam in Tirol, in den Räumlichkeiten von Physioklee.</p>"),
    ("Wie vereinbare ich einen Termin?", f'<p>Ein Anruf unter <a href="tel:{TEL_HREF}">{TEL}</a> genügt. Sie können auch eine E-Mail an <a href="mailto:{MAIL}">{MAIL}</a> schreiben.</p>'),
    ("Was muss ich zum ersten Termin mitbringen?",
     f"<p>Bitte bringen Sie eine Verordnung Ihres Fach- bzw. Hausarztes mit, in der die Therapieleistungen sowie die Anzahl und Dauer der Sitzungen aufgelistet sind (z. B. 8x Ergotherapie 45 min.). Alle Schritte stehen unter {A(WEG, 'Ihr Weg zur Therapie')}.</p>"),
    ("Was kostet die Behandlung in der Praxis?", f"<p>Für ärztlich verordnete Ergotherapie kosten 30 Minuten € 47,–, 45 Minuten € 70,– und 60 Minuten € 94,–. Alle Krankenkassen refundieren einen erheblichen Teil der Behandlungskosten. Siehe {A(PREISE, 'Preise')}.</p>"),
    ("Wie kann ich einen Termin absagen oder verschieben?", "<p>Therapien müssen bis mindestens 24 Stunden vor dem vereinbarten Termin per Telefon oder E-Mail abgesagt oder verschoben werden. Ansonsten wird die Therapie automatisch verrechnet.</p>"),
    ("Welche Räume gibt es in der Praxis?", "<p>Die Praxis hat einen Empfangsbereich, einen Warteraum, einen Therapieraum mit Behandlungsliege und einen Trainingsraum. Bilder finden Sie weiter oben auf dieser Seite.</p>"),
    ("Wer behandelt mich?", f"<p>Ihre Therapeutin ist die diplomierte Ergotherapeutin {A(VERO, 'Veronika Flöck')}.</p>"),
]

PAGES[""] = dict(nav="Startseite", raw=True, title=f"Ergotherapie Absam bei Hall in Tirol | {NAME}",
                 desc="Ergotherapie in Absam bei Hall in Tirol: Schulterrehabilitation, Taping, Koordinationstraining, Manuelle Therapie und Narbenbehandlung bei Veronika Flöck.",
                 h1="", teaser="", parent=None, card="feinmotorik", body="")
PAGES[VERO] = dict(nav="Veronika Flöck", h1="Ergotherapeutin Veronika Flöck", title=f"Ergotherapeutin Veronika Flöck | {NAME} Absam",
                   desc="Veronika Flöck ist Ihre Ergotherapeutin im Fachbereich Hand- und Schulterrehabilitation in Absam bei Hall in Tirol und Umgebung.",
                   teaser="Diplomierte Ergotherapeutin mit Schwerpunkt Hand-, Ellbogen-, Schulter- und Wirbelsäulenrehabilitation.", card="veronika", related=[ANGEBOT, PRAXIS, WEG],
                   body=f"""<h2>Beruflicher Werdegang</h2>[[veronika]]
<h3>Seit 2014</h3><p>Freiberufliche Ergotherapeutin im Fachbereich Hand-, Ellbogen-, Schulter- und Wirbelsäulenrehabilitation und weitläufigem {A(ANGEBOT, 'Therapieangebot')}, aktuelle {A(PRAXIS, 'Praxis in Absam in Tirol')}.</p>
<h3>Seit 2009</h3><p>Diplomierte Ergotherapeutin im Landeskrankenhaus Hall in Tirol, Fachbereich Psychiatrie in der allgemeinen Aufnahme- bzw. Akutstation mit geschlossener Abteilung.</p><p><em>Aufgaben:</em></p>
{lst(["Arbeit mit akutpsychiatrischen KlientInnen (Altersgruppe 18 bis ca. 95 Jahre)", "Individuelle Einzelbetreuung und Durchführung von Gruppenangeboten im psychischen, geriatrischen und arbeitstherapeutischen Bereich", "Schwerpunkte: Kognitives Training und Arbeitstherapie", "PraktikantInnenanleitung"])}
<h3>2010 – 2012 und 2015 – 2017</h3><p>Leitende Ergotherapeutin im Landeskrankenhaus Hall in Tirol – Psychiatrie und Psychotherapie B</p>
<h2>Ausbildung und Weiterbildung</h2>
{lst(["<strong>2006 – 2009</strong> Akademie für den ergotherapeutischen Dienst im Ausbildungszentrum West Innsbruck, Abschluss mit Diplom", A(P['manuelle'], "Manuelle Therapie") + " für Schulter, Unterarm, Ellbogen, Hand, Finger, Daumen", A(P['narben'], "Narbenentstörung") + " (inkl. Schröpfen)", A(P['taping'], "Medical Taping Concept"), "Myofasziale " + A(P['trigger'], "Triggerpunktbehandlung") + " (IMTT)", A(P['tuina'], "Tuina Orthopädie"), "Faszienyoga", "Behandlungsmethode nach Hentschel"])}"""
)
PAGES[PRAXIS] = dict(nav="Praxis in Absam", h1="Ergotherapie Praxis in Absam in Tirol", title=f"Praxis für Ergotherapie in Absam | {NAME}",
                     desc="Ergotherapie Praxis in der Salzbergstraße 13a in 6067 Absam bei Hall in Tirol: Therapieraum, Trainingsraum, Wartebereich und Antworten auf häufige Fragen.",
                     teaser="Ich begrüße Sie in den Räumlichkeiten von Physioklee in der Salzbergstraße 13a in 6067 Absam.", card="p_liege2", related=[VERO, WEG, PREISE], faq=FAQ_PRAXIS,
                     body="""<p class="lead">Ich begrüße Sie in den Räumlichkeiten von <a href="https://www.physioklee.at" rel="noopener">Physioklee</a> in der Salzbergstraße 13a in 6067 Absam.</p>
<address>Ergotherapie Flöck<br>Salzbergstraße 13a<br>6067 Absam, Tirol</address>
<div class="gallery">[[p_liege2]][[p_empfang]][[p_liege]][[p_warte]][[p_training]]</div>""")
PAGES[ERGO] = dict(nav="Ergotherapie – Was ist das?", h1="Ergotherapie – Was ist das?", title=f"Was ist Ergotherapie? | {NAME} Absam",
                   desc="Hand- und Schulterrehabilitation umfasst die Ergotherapie von Patienten mit angeborenen, traumatischen und degenerativen Erkrankungen der oberen Extremität.",
                   teaser="Rehabilitation der Wirbelsäule und der oberen Extremität – mit dem Ziel größtmöglicher Selbstständigkeit und Lebensqualität im Alltag.", card="schiene2",
                   related=[ANGEBOT, WEG, P["manuelle"]],
                   body=f"""[[schiene2]]<p><strong>Ergotherapie</strong> setzt sich zusammen aus den griechischen Begriffen <strong>„ergon“</strong> – Tat, Werk, Arbeit und <strong>„therapeia“</strong> – Unterstützung, Behandlung.</p>
<h2>Rehabilitation der Wirbelsäule und Oberen Extremität</h2>
<p>Bei angeborenen, traumatischen und degenerativen Erkrankungen der oberen Extremität bzw. Wirbelsäule können Einschränkungen der Funktionen im sensorischen und motorischen Bereich und Fehlstellungen von Gelenken entstehen oder Schmerzen auftreten.</p>
<p>Zentrales Ziel in jeder Behandlung ist, die größtmögliche Selbstständigkeit und Lebensqualität im persönlichen Alltag zu erhalten, zu entwickeln bzw. wieder zu gewinnen.</p>
<h3>Beispiele für Erkrankungen und Überlastungssyndrome</h3>
{lst(["CRPS", "Morbus Dupuytren (Dupuytren-Kontraktur)", "Nervenkompressionssyndrome (z. B. Karpaltunnel, Sulcus ulnaris, u. a.)", "Sehnen- oder Muskelansatzschmerzen (z. B. „Tennis- oder Golferellenbogen“)", "Tendovaginitis (Sehnenscheidenentzündung)", "Polyarthrose, Polyarthritis", "Knochenbrüche (z. B. Distale Radiusfraktur)", "Impingement-Syndrom", "Frozen-Shoulder", "Schulterinstabilität", "Cervikalsyndrom", "Spannungskopfschmerz", "Migräne", "Bandscheibenvorfälle"])}
<h3>Zu den Verletzungen gehören unter anderem</h3>
{lst(["Frakturen", "Amputationen", "Schnittverletzungen", "Sehnenverletzungen", "Bandverletzungen und Luxationen (Verrenkungen)", "Polytraumen (Kombinationsverletzungen)", "Nervenverletzungen", "Kontusionen (Quetschungen)", "Distorsionen (Verstauchungen)", "Verbrennungen", "Verspannungen"])}
<h3>Dazu bietet die Ergotherapie weitläufige Therapieangebote an, wie z. B.:</h3>
{lst([A(P['manuelle'], "Manuelle Therapie"), A(P['oedem'], "Ödemreduktion"), A(P['taping'], "Taping"), A(P['trigger'], "Triggerpunkttherapie"), A(P['narben'], "Narbenbehandlung")])}
<h2>Bedarf oder Interesse an Ergotherapie in Tirol?</h2>
<p>Sollten Sie Bedarf oder Interesse für Ergotherapie haben, dann finden Sie unter „{A(WEG, 'Ihr Weg zur Therapie')}“ die notwendigen Schritte für Ihre Ergotherapie-Einheiten.</p>""")
PAGES[ANGEBOT] = dict(nav="Therapieangebot", h1="Therapieangebot in Absam in Tirol", title=f"Therapieangebot Ergotherapie Absam | {NAME}",
                      desc="Therapieangebot in Absam: Medical Taping, Schienenbehandlung, Hilfsmittelberatung, Sensibilitätstraining, Triggerpunkt-, Narben- und Ödembehandlung.",
                      teaser="Medical Taping, Schienenbehandlung, Manuelle Therapie, Narbenbehandlung und mehr im Überblick.", card="taping", related=[ERGO, WEG, PRAXIS], faq=FAQ_ANGEBOT,
                      body="", services=True)
PAGES[WEG] = dict(nav="Ihr Weg zur Therapie", h1="Ihr Weg zur Therapie in Tirol", title=f"Ihr Weg zur Ergotherapie in Absam | {NAME}",
                  desc="Wie ist der Weg zur Therapie? Ein Anruf genügt – die Verordnung vom Fach- bzw. Hausarzt bitte zur Behandlung mitnehmen.",
                  teaser="Verordnung mitbringen, Therapieserie, Rechnung und Kostenrückerstattung – so läuft Ihre Ergotherapie ab.", card="sensib", related=[PREISE, PRAXIS, ERGO],
                  body=f"""<p class="lead">Nachfolgend wird der Ablauf Ihrer Therapie in der {A(PRAXIS, 'Ergotherapie Praxis in Absam in Tirol')} oder auch direkt bei Ihnen beschrieben.</p>
<h2>Vorbereitung auf die Ergotherapie in Tirol</h2>
<p>Nehmen Sie bitte zum ersten Termin eine Verordnung von Ihrem zuständigen Facharzt bzw. Hausarzt mit, in dem die Therapieleistungen sowie die Anzahl und Dauer der Sitzungen genau aufgelistet sind (z. B. 8x Ergotherapie 45 min.).</p>
<p>Die Verordnung ist nun Ihrer Krankenkasse zu übermitteln, welche die verschriebenen Therapieeinheiten bewilligt.</p>
<h2>Verrechnung der Ergotherapie</h2>
<p>Am Ende einer Therapieserie bekommen Sie von mir eine Rechnung ausgestellt, die vorab von Ihnen per Online-Überweisung, Einzahlungsschein oder bar innerhalb von 10 Tagen zu bezahlen ist.</p>
<p>Anschließend ist es nötig, die Rechnung, die bewilligte Verordnung und eine Bestätigung für die Einzahlung bei Ihrer Kasse einzureichen. Rückwirkend bekommen Sie einen Teil der Kosten von der jeweiligen Krankenkasse zurückerstattet. Falls Sie eine Zusatzversicherung haben, kann der restliche Teil von dieser beglichen werden.</p>
<h2>Therapien absagen oder verschieben</h2>
<p>Therapien müssen bis mindestens 24 Stunden vor der eigentlichen Terminvereinbarung per Telefon oder E-Mail abgesagt oder verschoben werden. Ansonsten wird diese Therapie automatisch verrechnet.</p>
<p>Informationen über meine Tarife finden Sie in der <strong>{A(PREISE, 'Preisliste')}</strong>.</p>""")
PAGES[PREISE] = dict(nav="Preise", h1="Preise", title=f"Preise Ergotherapie Absam | {NAME}",
                     desc="Preise für ärztlich verordnete Ergotherapie in Absam: 30 Min. € 47,–, 45 Min. € 70,–, 60 Min. € 94,–. Krankenkassen erstatten einen Teil der Kosten.",
                     teaser="Für ärztlich verordnete Ergotherapie: 30 Min. € 47,–, 45 Min. € 70,–, 60 Min. € 94,–.", parent=WEG, related=[WEG, PRAXIS, ANGEBOT],
                     body="""<p>Für <strong>ärztlich verordnete Ergotherapie</strong> verrechne ich:</p>
<table><caption class="sr">Preise pro Therapieeinheit</caption><tbody><tr><th scope="row">30 min.</th><td>€ 47,–</td></tr><tr><th scope="row">45 min.</th><td>€ 70,–</td></tr><tr><th scope="row">60 min.</th><td>€ 94,–</td></tr></tbody></table>
<p>(Letzte Tarifanpassung: 09/2024)</p>
<p>Sonstige Behandlungen, wie z. B. Schienen, werden <strong>separat</strong> verrechnet.</p>
<p><strong>Alle Krankenkassen refundieren einen erheblichen Teil der Behandlungskosten.</strong><br>Ich informiere Sie gerne über die jeweiligen Kostenübernahmen.</p>
<p><strong>Im Rahmen einer Gesundheitsprävention (z. B. Massagen) können Sie natürlich auch als SelbstzahlerIn zu mir kommen.</strong></p>""")
PAGES["impressum"] = dict(nav="Impressum", h1="Impressum Ergotherapie Absam in Tirol", title=f"Impressum | {NAME}", desc="Impressum von Veronika Flöck, Ergotherapie in Absam in Tirol.", noindex=True, teaser="", related=[],
                          body=f"""<p>Veronika Flöck<br>{A(PRAXIS, 'Salzbergstraße 13a<br>6067 Absam')}<br>{TEL}<br><a href="mailto:{MAIL}">{MAIL}</a></p>
<p>Unternehmensgegenstand:<br>Ergotherapie, therapeutische Dienstleistungen</p><p>Steuernummer:<br>81 151/8307</p>
<h2>Ergotherapie Flöck in Branchenbüchern</h2><ul><li><a href="https://www.firma.at/dfb4a4926e9d8a7be1101208ca775d87" rel="noopener">www.firma.at</a></li><li>www.herold.at</li></ul>""")
PAGES["datenschutz"] = dict(nav="Datenschutzerklärung", h1="Datenschutzerklärung", title=f"Datenschutzerklärung | {NAME}", noindex=True, teaser="", related=[],
                            desc="Datenschutzerklärung von Ergotherapie Flöck: Informationen zur Verarbeitung Ihrer Daten nach DSGVO und TKG 2003.",
                            body=f"""<p>Der Schutz Ihrer persönlichen Daten ist uns ein besonderes Anliegen. Wir verarbeiten Ihre Daten daher ausschließlich auf Grundlage der gesetzlichen Bestimmungen (DSGVO, TKG 2003). In diesen Datenschutzinformationen informieren wir Sie über die wichtigsten Aspekte der Datenverarbeitung im Rahmen unserer Website.</p>
<h2>Kontakt mit uns</h2><p>Wenn Sie per E-Mail Kontakt mit uns aufnehmen, werden Ihre angegebenen Daten zwecks Bearbeitung der Anfrage und für den Fall von Anschlussfragen sechs Monate bei uns gespeichert. Diese Daten geben wir nicht ohne Ihre Einwilligung weiter.</p>
<h2>Cookies und Web-Analyse</h2><p>Diese Website setzt keine Cookies und verwendet keine Webanalyse- oder Tracking-Dienste. Es werden keine Schriftarten, Skripte oder Inhalte von Drittanbietern nachgeladen.</p>
<h2>Hosting</h2><p>Diese Website wird über GitHub Pages bereitgestellt. Beim Aufruf der Seiten können dabei technisch notwendige Verbindungsdaten (z. B. die IP-Adresse) durch den Hosting-Anbieter verarbeitet werden. Die Verarbeitung erfolgt auf Basis von Art 6 Abs 1 lit f DSGVO (berechtigtes Interesse an einem sicheren und stabilen Betrieb der Website).</p>
<h2>Ihre Rechte</h2><p>Ihnen stehen grundsätzlich die Rechte auf Auskunft, Berichtigung, Löschung, Einschränkung, Datenübertragbarkeit, Widerruf und Widerspruch zu. Wenn Sie glauben, dass die Verarbeitung Ihrer Daten gegen das Datenschutzrecht verstößt oder Ihre datenschutzrechtlichen Ansprüche sonst in einer Weise verletzt worden sind, können Sie sich bei der Aufsichtsbehörde beschweren. In Österreich ist dies die Datenschutzbehörde.</p>
<p>Sie erreichen uns unter folgenden Kontaktdaten:<br>Veronika Flöck<br>E-Mail: <a href="mailto:{MAIL}">{MAIL}</a><br>Mobil: {TEL}</p>""")
PAGES["sitemap"] = dict(nav="Sitemap", h1="Sitemap Ergotherapie Tirol", title=f"Sitemap | {NAME}", desc="Alle Seiten von Ergotherapie Flöck in Absam auf einen Blick.", noindex=True, teaser="", related=[], sitemap=True, body="")

for k, p in PAGES.items():
    p.setdefault("parent", "" if k else None)
    p.setdefault("related", [])
    p.setdefault("noindex", False)

resolve = lambda r: PATH.get(r, r)

# ---------------------------------------------------------------- DESIGN
CSS = """:root{--ink:#16302c;--spruce:#1f5a50;--moss:#e7efeb;--paper:#fbfcfa;--larch:#b8791f;--line:#cfdcd6;--mute:#4a6560}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;font:1.0625rem/1.65 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--paper)}
img{max-width:100%;height:auto;display:block}a{color:var(--spruce);text-underline-offset:.18em}a:hover{color:#123b34}
:focus-visible{outline:3px solid var(--larch);outline-offset:2px}
.wrap{max-width:68rem;margin:0 auto;padding:0 1.25rem}
.skip{position:absolute;left:-99rem}.skip:focus{left:1rem;top:1rem;background:#fff;padding:.5rem 1rem;z-index:9}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
h1,h2,h3,.brand b{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.2;font-weight:600}
h1{font-size:clamp(2rem,5vw,3rem);margin:.4em 0 .6em;text-wrap:balance}h2{font-size:1.65rem;margin:2em 0 .6em}h3{font-size:1.25rem;margin:1.6em 0 .4em}
p,li{max-width:68ch}.lead{font-size:1.25rem;line-height:1.55}.note{color:var(--mute);border-left:3px solid var(--larch);padding-left:1rem}
.top{background:#fff;border-bottom:1px solid var(--line)}.bar{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem 1.6rem;padding-top:.8rem;padding-bottom:.8rem}
.brand{display:flex;gap:.7rem;align-items:center;text-decoration:none;color:var(--ink);line-height:1.1}.brand b{font-size:1.3rem}.brand small{display:block;font-size:.85rem;color:var(--mute)}
.top nav{flex:1 1 26rem}.top ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:.2rem 1.2rem}.top li{max-width:none}
.top nav a{color:var(--ink);text-decoration:none;padding:.3rem 0;border-bottom:2px solid transparent}.top nav a:hover,.top nav a[aria-current]{border-color:var(--larch)}
.call{margin-left:auto;background:var(--spruce);color:#fff;padding:.55rem 1rem;border-radius:.4rem;text-decoration:none;font-weight:600}.call:hover{background:#123b34;color:#fff}
.crumbs{font-size:.9rem;color:var(--mute);padding-top:1.2rem}.crumbs ol{list-style:none;display:flex;flex-wrap:wrap;gap:.3rem;margin:0;padding:0}.crumbs li+li::before{content:"/";margin-right:.3rem}
.content{padding-bottom:1rem;display:flow-root}main{padding-bottom:3rem}
figure{margin:1.5rem 0;max-width:36rem}figure img{border-radius:.5rem}figcaption{font-size:.9rem;color:var(--mute);margin-top:.4rem}
.arch img,.vf img{border-radius:999px 999px .4rem .4rem}
@media(min-width:48rem){figure.side{float:right;width:16rem;margin:.5rem 0 1rem 2.5rem}.hero{grid-template-columns:1.1fr .9fr}}
.hero{display:grid;gap:2rem;align-items:center;padding-top:2.5rem;padding-bottom:1rem}.hero figure{margin:0}
.btns{display:flex;flex-wrap:wrap;gap:.6rem;margin-top:1rem}.btn{display:inline-block;padding:.55rem 1rem;border-radius:.4rem;border:2px solid var(--spruce);text-decoration:none;font-weight:600}.btn.p{background:var(--spruce);color:#fff}.btn.p:hover{background:#123b34;color:#fff}
.cards{list-style:none;padding:0;margin:1.2rem 0;display:grid;gap:1.1rem;grid-template-columns:repeat(auto-fill,minmax(15rem,1fr))}.cards li{max-width:none}
.cards a{display:block;height:100%;text-decoration:none;color:inherit;border:1px solid var(--line);border-radius:.6rem;overflow:hidden;background:#fff}.cards a:hover{border-color:var(--spruce)}
.cards img{aspect-ratio:3/2;object-fit:cover;width:100%;border-radius:0}.cards b{display:block;font:600 1.1rem Georgia,serif;color:var(--spruce);padding:.8rem 1rem .2rem}.cards span{display:block;padding:0 1rem 1rem;font-size:.95rem;color:#3d5550}
.related .cards span{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.chips{list-style:none;display:flex;flex-wrap:wrap;gap:.5rem;padding:0}.chips li{max-width:none}.chips a{display:block;border:1px solid var(--line);background:#fff;border-radius:2rem;padding:.3rem .9rem;text-decoration:none}.chips a:hover{border-color:var(--spruce)}
.gallery{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));align-items:start}.gallery figure{margin:0;max-width:none}
.faq details{border-top:1px solid var(--line);padding:.9rem 0}.faq details:last-child{border-bottom:1px solid var(--line)}.faq summary{cursor:pointer;font-weight:600;list-style:none;display:flex;justify-content:space-between;gap:1rem}
.faq summary::-webkit-details-marker{display:none}.faq summary::after{content:"+";color:var(--larch);font-size:1.4rem;line-height:1}.faq details[open] summary::after{content:"–"}.faq details>div{padding-top:.5rem}
table{border-collapse:collapse;margin:1.2rem 0;min-width:16rem}th,td{padding:.7rem 1.4rem;border-bottom:1px solid var(--line);text-align:left}td{text-align:right;font-weight:600}
address{font-style:normal;border-left:3px solid var(--larch);padding-left:1rem;margin:1.2rem 0}
.vf{display:flex;gap:1.5rem;align-items:center;background:var(--moss);border-radius:.8rem;padding:1.5rem;margin-top:3rem}.vf img{width:7rem;height:7rem;object-fit:cover;flex:none}.vf h2{margin:0 0 .4rem;font-size:1.35rem}.vf p{margin:.3rem 0}
@media(max-width:40rem){.vf{flex-direction:column;align-items:flex-start}}
footer{background:var(--spruce);color:#eaf2ee;padding:2.5rem 0 1.5rem;font-size:.95rem}footer a{color:#fff}footer h2{font-size:1.1rem;margin:0 0 .6rem;color:#fff}footer ul{list-style:none;margin:0;padding:0}footer li{margin:.3rem 0}
.fcols{display:grid;gap:2rem;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr))}.copy{margin-top:2rem;border-top:1px solid rgba(255,255,255,.25);padding-top:1rem}"""

NAV = [(VERO, "Veronika Flöck"), (PRAXIS, "Praxis"), (ERGO, "Was ist Ergotherapie?"), (ANGEBOT, "Therapieangebot"), (WEG, "Ihr Weg zur Therapie")]
ADDR = dict(streetAddress="Salzbergstraße 13a", postalCode="6067", addressLocality="Absam", addressRegion="Tirol", addressCountry="AT")


def cards(items):
    out = ""
    for i in items:
        im = pic(i["img"], "(min-width:48rem) 20rem, 100vw") if i.get("img") else ""
        out += f'<li><a href="{i["href"]}">{im}<b>{esc(i["title"])}</b><span>{i["text"]}</span></a></li>'
    return f'<ul class="cards">{out}</ul>'


def card(k):
    k = resolve(k)
    p = PAGES[k]
    return dict(href=u(k + "/"), title=p["nav"], text=p["teaser"], img=p.get("card"))


def faq_html(items):
    return '<section class="faq"><h2>Häufige Fragen</h2>' + "".join(f"<details><summary>{q}</summary><div>{a}</div></details>" for q, a in items) + "</section>"


def home_body():
    tiles = cards([card(PRAXIS), card(VERO), card(WEG), card(ERGO)])
    return f"""<section class="wrap hero"><div><h1>Ergotherapie in Absam bei Hall in Tirol</h1>
<p class="lead">Ergotherapie Flöck bietet Schulterrehabilitation, Taping, Koordinationstraining, Manuelle Therapie und Narbenbehandlung.</p>
<div class="btns"><a class="btn p" href="tel:{TEL_HREF}">Termin vereinbaren: {TEL}</a><a class="btn" href="{u(WEG + '/')}">Ihr Weg zur Therapie</a></div></div>
<figure class="arch">{pic('feinmotorik', '(min-width:48rem) 40vw, 100vw', eager=True)}</figure></section>
<section class="wrap"><h2>Mehr über Ergotherapie Flöck in Absam in Tirol</h2>{tiles}</section>
<section class="wrap"><h2>Therapieangebot: Taping, Manuelle Therapie, Narbenbehandlung</h2>
<p>Das Therapieangebot umfasst unter anderem:</p><ul class="chips">{''.join(f'<li><a href="{u(P[k] + "/")}">{esc(PAGES[P[k]]["nav"])}</a></li>' for k in SERV)}</ul>
<p><a href="{u(ANGEBOT + '/')}">Alle Therapien im Überblick</a></p>
<h2>Praxis in der Salzbergstraße</h2><address>Salzbergstraße 13a<br>6067 Absam in Tirol</address></section>"""


def sitemap_body():
    top = [VERO, PRAXIS, ERGO, ANGEBOT, WEG]
    li = lambda k: f'<li><a href="{u(k + "/")}">{esc(PAGES[k]["nav"])}</a></li>'
    return (f'<h2>Seiten</h2><ul><li><a href="{u()}">Startseite</a></li>' + "".join(li(k) for k in top) + li(PREISE) + "</ul><h2>Therapieangebot</h2><ul>"
            + "".join(li(P[k]) for k in SERV + ["tuina"]) + "</ul><h2>Rechtliches</h2><ul>" + li("impressum") + li("datenschutz") + "</ul>")


def render(key, p, name404=False):
    url = f"{SITE_URL}{BASE}/{key + '/' if key else ''}"
    om = META[p.get("card") or "feinmotorik"]
    og = f"{SITE_URL}{BASE}/img/{om['slug']}-og.jpg"
    # Brotkrumen
    chain, k = [], key
    while k is not None:
        chain.append(k)
        k = PAGES[k]["parent"]
    chain.reverse()
    crumbs = ""
    if key:
        crumbs = '<nav class="crumbs" aria-label="Brotkrumen"><ol>' + "".join(
            f'<li><a href="{u(c + "/" if c else "")}">{esc(PAGES[c]["nav"])}</a></li>' if c != key else f'<li aria-current="page">{esc(p["nav"])}</li>' for c in chain) + "</ol></nav>"
    ld = []
    if key:
        ld.append({"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": PAGES[c]["nav"], "item": f"{SITE_URL}{BASE}/{c + '/' if c else ''}"} for i, c in enumerate(chain)]})
    if key in ("", PRAXIS):
        ld.append({"@type": "MedicalBusiness", "name": NAME, "url": f"{SITE_URL}{BASE}/", "telephone": TEL, "email": MAIL, "image": og, "priceRange": "€47–€94",
                   "address": {"@type": "PostalAddress", **ADDR}, "areaServed": ["Absam", "Hall in Tirol"], "medicalSpecialty": "Ergotherapie"})
    if key == VERO:
        ld.append({"@type": "Person", "name": "Veronika Flöck", "jobTitle": "Diplomierte Ergotherapeutin", "url": url, "image": og,
                   "worksFor": {"@type": "MedicalBusiness", "name": NAME, "url": f"{SITE_URL}{BASE}/"}})
    if p.get("faq"):
        ld.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": html.unescape(re.sub(r"<[^>]+>|@@", "", a))}} for q, a in p["faq"]]})
    ldj = "".join(f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", **x}, ensure_ascii=False, separators=(",", ":"))}</script>' for x in ld)

    if p.get("raw"):
        main = home_body()
    else:
        body = sitemap_body() if p.get("sitemap") else (
            f'<p class="lead">Nachfolgend finden Sie eine Übersicht des Therapieangebots von Ergotherapie Absam in Tirol – Ergotherapie Flöck mit Ihrer {A(VERO, "Therapeutin Veronika Flöck")}.</p>'
            + cards([card(P[k]) for k in SERV]) if p.get("services") else p["body"])
        faq = faq_html(p["faq"]) if p.get("faq") else ""
        rel = f'<section class="related"><h2>Das könnte Sie auch interessieren</h2>{cards([card(r) for r in p["related"]])}</section>' if p["related"] else ""
        main = f'<div class="wrap content">{crumbs}<h1>{esc(p["h1"])}</h1>{body}{faq}{rel}</div>'
    if key == VERO:
        vf = f'<h2>Ihre Ergotherapeutin: Veronika Flöck</h2><p>Termine vereinbaren Sie telefonisch oder per E-Mail, die Verordnung Ihres Arztes bringen Sie bitte zum ersten Termin mit.</p><div class="btns"><a class="btn p" href="@@{WEG}/@@">So kommen Sie zur Therapie</a><a class="btn" href="tel:{TEL_HREF}">{TEL}</a></div>'
    else:
        vf = f'<h2>Ihre Ergotherapeutin: Veronika Flöck</h2><p>Diplomierte Ergotherapeutin mit Schwerpunkt Hand-, Ellbogen-, Schulter- und Wirbelsäulenrehabilitation, freiberuflich in Absam tätig seit 2014.</p><div class="btns"><a class="btn p" href="@@{VERO}/@@">Mehr über Veronika Flöck</a><a class="btn" href="tel:{TEL_HREF}">{TEL}</a></div>'
    main += f'<div class="wrap"><aside class="vf">{pic("veronika", "7rem")}<div>{vf}</div></aside></div>'
    main = re.sub(r"\[\[(\w+)\]\]", lambda m: f'<figure{" class=side" if m[1] == "veronika" else ""}>{pic(m[1])}{"" if m[1] in NOCAP else "<figcaption>" + esc(META[m[1]]["alt"]) + "</figcaption>"}</figure>', main)
    main = re.sub(r"@@(.*?)@@", lambda m: u(m[1]), main).replace("<figure class=side>", '<figure class="side arch">')

    nav = "".join(f'<li><a href="{u(k + "/")}"{" aria-current=page" if key == k or key.startswith(k + "/") else ""}>{l}</a></li>' for k, l in NAV)
    fl = lambda k, t=None: f'<li><a href="{u(k + "/")}">{esc(t or PAGES[k]["nav"])}</a></li>'
    foot = (f'<footer><div class="wrap"><div class="fcols"><div><h2>{NAME}</h2><address style="border:0;padding:0">Veronika Flöck<br>Salzbergstraße 13a<br>6067 Absam in Tirol<br><a href="tel:{TEL_HREF}">{TEL}</a><br><a href="mailto:{MAIL}">{MAIL}</a></address></div>'
            f'<div><h2>Therapieangebot</h2><ul>{"".join(fl(P[k]) for k in SERV + ["tuina"])}</ul></div>'
            f'<div><h2>Informationen</h2><ul>{fl(VERO)}{fl(PRAXIS)}{fl(ERGO)}{fl(WEG)}{fl(PREISE)}</ul></div></div>'
            f'<p class="copy">© {TODAY.year} {NAME}. Alle Rechte vorbehalten. <a href="{u("impressum/")}">Impressum</a> – <a href="{u("datenschutz/")}">Datenschutzerklärung</a> – <a href="{u("sitemap/")}">Sitemap</a></p></div></footer>')
    robots = "noindex,follow" if p["noindex"] else "index,follow,max-image-preview:large"
    page = f"""<!doctype html><html lang="de-AT"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(p["title"])}</title><meta name="description" content="{esc(p["desc"])}"><meta name="robots" content="{robots}"><meta name="theme-color" content="#1f5a50">
<link rel="canonical" href="{url}"><link rel="icon" type="image/png" href="{u('favicon.png')}"><link rel="apple-touch-icon" href="{u('favicon.png')}">
<meta property="og:type" content="website"><meta property="og:locale" content="de_AT"><meta property="og:site_name" content="{NAME}"><meta property="og:title" content="{esc(p["title"])}">
<meta property="og:description" content="{esc(p["desc"])}"><meta property="og:url" content="{url}"><meta property="og:image" content="{og}"><meta property="og:image:width" content="{om["w"]}"><meta property="og:image:height" content="{om["h"]}">
<meta name="twitter:card" content="summary_large_image"><style>{CSS}</style>{ldj}</head><body>
<a class="skip" href="#main">Zum Inhalt springen</a>
<header class="top"><div class="wrap bar"><a class="brand" href="{u()}"><img src="{u('img/logo.webp')}" width="40" height="40" alt=""><span><b>{NAME}</b><small>Ergotherapie in Absam in Tirol</small></span></a>
<nav aria-label="Hauptmenü"><ul>{nav}</ul></nav><a class="call" href="tel:{TEL_HREF}">{TEL}</a></div></header>
<main id="main">{main}</main>{foot}</body></html>"""
    return page


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    build_images()
    warn = []
    for k, p in PAGES.items():
        if len(p["title"]) > 62: warn.append(f"Titel zu lang ({len(p['title'])}): {k}")
        if len(p["desc"]) > 165: warn.append(f"Beschreibung zu lang ({len(p['desc'])}): {k}")
        out = DIST / k / "index.html" if k else DIST / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(k, p), encoding="utf-8")
    nf = dict(nav="Seite nicht gefunden", h1="Seite nicht gefunden", title=f"Seite nicht gefunden | {NAME}", desc="Diese Seite wurde nicht gefunden.", noindex=True, parent="", teaser="", card=None, related=[ANGEBOT, VERO, WEG],
              body=f'<p class="lead">Diese Seite gibt es leider nicht (mehr). Zur {A("", "Startseite")} oder direkt zu den passenden Themen:</p>')
    (DIST / "404.html").write_text(render_404(nf), encoding="utf-8")
    order = ["", VERO, PRAXIS, ERGO, ANGEBOT, WEG, PREISE]
    urls = order + [k for k, p in PAGES.items() if k not in order and not p["noindex"] and not p.get("sitemap")]
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(
        f"<url><loc>{SITE_URL}{BASE}/{k + '/' if k else ''}</loc><lastmod>{TODAY}</lastmod></url>" for k in urls) + "</urlset>", encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}{BASE}/sitemap.xml\n", encoding="utf-8")
    (DIST / ".nojekyll").write_text("")
    if (ROOT / "CNAME").exists():
        shutil.copy(ROOT / "CNAME", DIST / "CNAME")
    sizes = {k or "start": (DIST / k / "index.html" if k else DIST / "index.html").stat().st_size for k in PAGES}
    print(f"{len(PAGES)} Seiten gebaut, größte HTML-Datei: {max(sizes.values()) / 1024:.1f} KB")
    print(*warn, sep="\n")


def render_404(nf):
    PAGES["404"] = nf
    try:
        html_ = render("404", nf)
    finally:
        del PAGES["404"]
    return html_.replace(f'<link rel="canonical" href="{SITE_URL}{BASE}/404/">', "")


if __name__ == "__main__":
    main()
