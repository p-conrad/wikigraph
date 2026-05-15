"""
Enthält die notwendigen Funktionen, um einen Wikipedia-Artikel herunterzuladen,
weiterzuverarbeiten und die relevanten Links daraus zu extrahieren.
"""

from collections import namedtuple
from threading import Thread
import xml.etree.ElementTree as ET
import re
import sys
import requests

# Wikipedia-Referenz mit Artikelname, zugehörigen Link sowie der Distanz zum Ursprung.
# Der Name kann verwendet werden, um die Verbindung dem Graphen hizuzufügen,
# während mittels des Links nach weiteren Verbindungen gesucht werden kann.
WikiRef = namedtuple("WikiRef", "name url distance")


def fix_html(html):
    """
    Ersetzt Sonderzeichen wie '&auml;' in einem HTML-String und filtert Skripte heraus.
    Die Auswahl beschränkt sich auf die Symbole, die von ElementTree als
    ungültige Syntax betrachtet werden (v.a. Umlaute und einige Steuerzeichen).
    Die 'unescape'-Methode aus dem 'html'-Modul hat eine ähnliche Funktion,
    allerdings ersetzt sie auch Sonderzeichen z.B. in Links, was vom
    ElementTree wiederum auch als ungültige Syntax betrachtet wird.
    """
    unescaped = (
        html.replace("&auml;", "ä")
        .replace("&ouml;", "ö")
        .replace("&uuml;", "ü")
        .replace("&Auml;", "Ä")
        .replace("&Ouml;", "Ö")
        .replace("&Uuml;", "Ü")
        .replace("&szlig;", "ß")
        .replace("&lrm;", "")
        .replace("&rlm;", "")
    )
    # Zum Schluss entfernen wir noch die <script>-Tags heraus.
    # Die <script>-Tags sind Minenfelder, da sie nicht selten Symbole enthalten,
    # die dem ElementTree nicht bekommen (z.B. '&'-Zeichen in Strings).
    return re.sub(r"<script.*?</script>", "", unescaped, re.MULTILINE)


def is_valid_article(title, href):
    """
    Bestimmt, ob ein gegebener Artikel mit Namen und Link ein gültiger Artikel ist.
    Kategorien und andere Wikipedia-Sonderseiten werden hierbei ausgeschlossen.
    """
    return (
        title is not None
        and not title.startswith("Kategorie:")
        and not title.startswith("Spezial:")
        and not title.startswith("Wikipedia:")
        and not title.startswith("Benutzer:")
        and not title.startswith("Hilfe:")
        and not title.startswith("Vorlage:")
        and href is not None
        and href.startswith("/wiki/")
        and "Datei:" not in href
    )


def get_connected_articles(url, currentDistance=0):
    """
    Lädt eine Wikipedia-Seite herunter und extrahiert daraus alle Links zu weiteren
    Artikeln. Gibt den Namen des abgerufenen Artikels und eine Menge der erreichbaren
    Artikel als WikiRef-Objekte zurück.
    """
    # Den Artikel herunterladen und dabei auf Fehler überprüfen.
    req = requests.get(url, timeout=2)
    if req.status_code != 200:
        raise RuntimeError(
            f"Konnte folgende URL nicht herunterladen:\n{url}\n"
            + f"HTTP-Statuscode: {req.status_code}"
        )

    # Wir benutzen den ElementTree, um uns die Suche nach Tags im heruntergeladenen
    # HTML-Dokument zu erleichtern. Hierzu 'reparieren' wir zunächst den Text
    # und erzeugen daraus schließlich die ElementTree-Instanz.
    try:
        fixed_text = fix_html(req.text)
        body = ET.fromstring(fixed_text).find("body")
    except ET.ParseError as e:
        # Sollte sich ElementTree beschweren, speichern wir die problematische Seite
        # und geben den Fehler aus, damit wir die fehlerhafte Stelle prüfen können.
        with open("debugfile.html", "w") as outfile:
            outfile.write(fixed_text)
        print(str(e))
        sys.exit(1)

    # Das <div> mit dem Inhalt des Artikels suchen, damit wir eine ganze Reihe
    # unnötiger Links schon gleich ausschließen können
    # Dieses <div> ist ein direktes Kind von <body> und hat die ID "content".
    divs = iter(body.findall("div"))
    while True:
        content = next(divs)
        if content.get("id") == "content":
            break

    # Den Seitentitel herausfiltern
    currentTitle = content.find("h1").text

    # Die relevanten Links suchen
    refs = set()
    for link in content.iter("a"):
        href = link.get("href")
        title = link.get("title")

        if not is_valid_article(title, href):
            continue

        refs.add(WikiRef(title, "https://de.wikipedia.org" + href, currentDistance + 1))

    return currentTitle, refs


class DownloadThread(Thread):
    """Ein Thread, um parallel mehrere Artikel herunterzuladen und zu verarbeiten."""

    def __init__(self, url, distance):
        Thread.__init__(self)
        self.url = url
        self.distance = distance

    def run(self):
        self.source, self.targets = get_connected_articles(self.url, self.distance)
