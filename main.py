#!/usr/bin/env python
"""
Enthält das Hauptprogrammn, um die Eingabe-Argumente abzufragen,
den Graphen aufzubauen, das Hauptmenü anzuzeigen sowie den Graphen zu zeichnen.
"""

import argparse
import random
import sys
from collections import namedtuple
from wikigraph import WikiGraph

# Wir benutzen dieses Tupel, um die zur Verfügung stehenden Aktionen zu beschreiben.
# Dabei ist 'call' eine aufrufbare Funktion, die keinen Parameter erwartet.
Action = namedtuple("Action", "call description")


def request_URL():
    """
    Fragt eine URL vom Nutzer ab und schlägt dabei einen zufälligen
    interessanten Artikel vor.
    """
    EXAMPLES = [
        ("Geschichte Londons", "https://de.wikipedia.org/wiki/Geschichte_Londons"),
        ("Earth Hour", "https://de.wikipedia.org/wiki/Earth_Hour"),
        ("Jena", "https://de.wikipedia.org/wiki/Jena"),
        ("Zahnpasta", "https://de.wikipedia.org/wiki/Zahnpasta"),
        ("Weimarer Republik", "https://de.wikipedia.org/wiki/Weimarer_Republik"),
        (
            "Python (Programmiersprache)",
            "https://de.wikipedia.org/wiki/Python_(Programmiersprache)",
        ),
        ("Wandernde Felsen", "https://de.wikipedia.org/wiki/Wandernde_Felsen"),
        ("Bonsai Kitten", "https://de.wikipedia.org/wiki/Bonsai_Kitten"),
        ("Barack Obama", "https://de.wikipedia.org/wiki/Barack_Obama"),
        ("Bemannte Raumfahrt", "https://de.wikipedia.org/wiki/Bemannte_Raumfahrt"),
    ]
    example = random.choice(EXAMPLES)
    url = input(f"URL des Start-Artikels eingeben [{example[0]}]: ")
    if not url:
        url = example[1]
    return url


def draw(graph):
    """Zeichnet den Graphen mithilfe von NetworkX."""
    try:
        import networkx as nx
        import matplotlib.pyplot as plt
    except ModuleNotFoundError as e:
        print("Eines der notwendigen Module wurde nicht gefunden.")
        print("Fehlermeldung: " + str(e))
        return

    def to_name_list(tupleList):
        """
        Erzeugt aus einer Liste von Tupeln (Name, Grad) eine Liste,
        die nur die Namen enthält.
        """
        return list(map(lambda x: x[0], tupleList))

    nxg = graph.convert_to_nx()
    # Wir versuchen, den Graphen in Schichten darzustellen. Um die Übersichtlichkeit
    # zumindest ein bisschen zu wahren, platzieren wir den Knoten mit dem höchsten
    # Ausgangsgrad in der Mitte, alle weiteren Knoten mit höheren Ausgangsgraden (>=1)
    # in der zweiten Schicht und verteilen den Rest auf eine dritte und vierte Schicht.
    # Hierzu nutzen wir Funktionen von NetworkX, um die Knoten nach dem Ausgangsgrad
    # zu sortieren.
    outdegreeSorted = sorted(nxg.out_degree(), key=lambda x: x[1], reverse=True)
    firstShell = to_name_list(outdegreeSorted[:1])
    secondShell = to_name_list(list(filter(lambda x: x[1] >= 1, outdegreeSorted[1:])))
    # Ein Drittel des Rests auf die dritte, die anderen zwei auf die vierte Schicht
    rest = list(filter(lambda x: x[1] < 1, outdegreeSorted[1:]))
    thirdShell = to_name_list(rest[: len(rest) // 3])
    fourthShell = to_name_list(rest[len(rest) // 3 :])

    # Für sehr kleine Graphen kann es vorkommen, dass einige der Schichten leer sind.
    # In diesem Fall müssen wir sie weglassen.
    shells = []
    for s in [firstShell, secondShell, thirdShell, fourthShell]:
        if s:
            shells.append(s)

    # Den Graphen zeichnen und anzeigen
    nx.draw_shell(nxg, nlist=shells, node_size=35, node_color="blue", with_labels=True)
    plt.show()


def menu(graph):
    """Gibt das Hauptmenü aus und fragt die Benutzereingabe ab."""
    validActions = {
        "A": Action(graph.print, "Den Graphen ausgeben."),
        "N": Action(graph.print_neighbors, "Die Nachbarn eines Knoten suchen"),
        "S": Action(graph.print_statistics, "Statistiken zum Graphen ausgeben"),
        "P": Action(graph.print_path, "Den Pfad zu einem Knoten im Graphen suchen"),
        "Z": Action(lambda: draw(graph), "Den Graphen zeichen"),
        "Q": Action(sys.exit, "Programm beenden."),
    }
    while True:
        print("")
        print("--------------------")
        print(" H A U P T M E N Ü ")
        print("--------------------")

        for shortcut, action in validActions.items():
            print("[{}] {}".format(shortcut, action.description))

        selection = input("Auswahl: ").upper()
        if selection in validActions:
            print("")
            validActions[selection].call()
        else:
            print("Eingabe ungültig.")


def main():
    """
    Hauptfunktion, die den ArgumentParser anlegt, die Start-URL abfragt, den Graphen
    anlegt und anschließend die Kontrolle an 'menu' weitergibt.
    """

    parser = argparse.ArgumentParser(
        description="Erzeugt ausgehend von einem Start-Artikel einen Wikipedia-Graphen"
    )
    parser.add_argument(
        "URL",
        type=str,
        help="Adresse des Wikipedia-Artikels, von dem begonnen werden soll",
        nargs="?",
    )
    parser.add_argument(
        "-k",
        "--maxnodes",
        type=int,
        default=500,
        help="Limit der Anzahl an Knoten im Graphen (Standard: 500)",
    )
    parser.add_argument(
        "-d",
        "--maxdepth",
        type=int,
        default=10,
        help="Maximale Tiefe des Graphen (Standard: 10)",
    )

    args = parser.parse_args()

    if args.URL is None:
        args.URL = request_URL()
    graph = WikiGraph(args.URL, args.maxnodes, args.maxdepth)

    menu(graph)


if __name__ == "__main__":
    main()
