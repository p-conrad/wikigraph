"""
Enthält Funktionen zur Darstellung und Aufbau des Wikpedia-Graphen.
"""

import queue
import textwrap
from functools import reduce
from download import get_connected_articles, DownloadThread


class WikiGraph:
    """Die Klasse, die den Wikipedia-Graphen darstellt."""

    def __init__(self, startURL, maxNodes, maxDepth):
        """
        Initialisiert den Graphen mit einer Start-URL.
        Ausgehend von dieser werden zunächst alle verbundenen Artikel gesucht
        und die Verbindungen dem Graph hinzugefügt. Zusätzlich wird der Name des
        Ursprungs gespeichert.
        """
        # Der Wiki-Graph wird als Adjazenzliste gespeichert, wobei ein Knoten durch
        # den Titel des Artikels identifiziert wird. Bei der Liste handelt es sich um
        # ein Dictionary, dessen Schlüssel die Knoten und Werte Mengen der mit diesem
        # Knoten verbundenen Artikel sind. Der Graph ist gerichtet, da die Verlinkung
        # nur in eine Richtung erfolgt.
        self.graph = dict()
        # Weiterhin speichern wir eine Menge der bereits abgearbeiteten Artikel, um
        # mehrfache Verarbeitungen zu vermeiden.
        self._finishedNodes = set()
        # Die noch nicht besuchten Artikel werden in einer Warteschlange gespeichert
        # und dort der Reihe nach abgearbeitet.
        self._openRefs = queue.Queue()

        # die Limits abspeichern
        self.maxNodes = maxNodes
        self.maxDepth = maxDepth

        # Den Namen des ersten Artikels sowie die damit verbundenen Artikel abrufen,
        # die Verbindungen in den Graphen einfügen und die verbundenen Artikel zur
        # Warteschlange hinzufügen
        firstSource, firstTargets = get_connected_articles(startURL, 0)
        self.insert(firstSource, firstTargets)
        self.origin = firstSource
        self.enqueue_articles(firstTargets)

        # Den Graphen erweitern, solange das Limit noch nicht erreicht oder 
        # überschritten wurde. Sollte die Liste der noch offenen Artikel leer sein,
        # gibt es keine Artikel mehr, die die maximale Distanz nicht überschreiten,
        # sodass wir an dieser Stelle ebenfalls fertig sind.
        while not self.is_full() and not self._openRefs.empty():
            self.explore()

        # Den Breitensuchbaum erzeugen und abspeichern
        self.bfsTree = self.breadth_first_search()

    @property
    def nodeCount(self):
        """Gibt die Menge der im Graphen enthaltenen Knoten zurück."""
        return len(self.graph)

    @property
    def edgeCount(self):
        """Gibt die Menge der im Graphen enthaltenen Kanten zurück."""
        return reduce(lambda acc, key: acc + len(self.graph[key]), self.graph, 0)

    @property
    def maxOutDegree(self):
        """Gibt Name und Grad des Knotens mit dem maximalen Ausgangsgrad zurück."""
        resultDegree = 0
        # Alle Knoten durchlaufen und den mit der längsten Adjazenzliste zurückgeben
        for node in self.graph:
            if len(self.graph[node]) > resultDegree:
                resultDegree = len(self.graph[node])
                resultName = node
        return resultName, resultDegree

    @property
    def maxInDegree(self):
        """Gibt Name und Grad des Knotens mit dem maximalen Eingangsgrad zurück."""
        # Adjazenliste aller Knoten durchlaufen und für jedes Auftreten eines Knotens
        # in einer Liste den Wert für diesen Knoten hochzählen
        inDegrees = {node: 0 for node in self.graph}
        for start in self.graph:
            for end in self.graph[start]:
                inDegrees[end] += 1

        return max(inDegrees.items(), key=lambda x: x[1])

    @property
    def density(self):
        """Gibt die Dichte des Graphen zurück."""
        return self.edgeCount / (self.nodeCount * (self.nodeCount - 1))

    def is_full(self):
        """Ermittelt, ob die maximale Anzahl an Knoten bereits erreicht wurde."""
        return self.nodeCount >= self.maxNodes

    def insert(self, source, targets):
        """
        Fügt eine Menge von Verbindungen zu einem Graphen hinzu.
        Dabei ist 'source' der Name des Artikels, von dem die Verbindung ausgeht,
        und 'targets' die Liste der damit verbundenen Artikel als WikiRef-Objekte.
        """
        # Falls der Artikel noch nicht als Knoten im Graphen existiert,
        # fügen wir diesen zunächst als Schlüssel mit einer leeren Adjazenzliste ein.
        # Ist der Graph bereits voll, brechen wir ab. Die gefundenen Verbindungen
        # gehen in diesem Fall unwiderruflich verloren.
        if source not in self.graph:
            if self.is_full():
                return
            self.graph[source] = set()

        for t in targets:
            # Das gleiche auch für die verbundenen Artikel.
            # Ist der Graph voll, beschränken wir uns auf das Hinzufügen
            # von Verbindungen zwischen bereits vorhandenen Knoten.
            if t.name not in self.graph:
                if self.is_full():
                    continue
                self.graph[t.name] = set()

            # Verbindung zum Graphen hinzufügen
            self.graph[source].add(t.name)

        # Den aktuellen Artikel als abgearbeitet markieren
        self._finishedNodes.add(source)

    def enqueue_articles(self, refs):
        """Fügt noch nicht abgearbeitete Artikel der Queue hinzu."""
        for ref in refs:
            self._openRefs.put(ref)

    def explore(self):
        """
        Erkundet weitere verbundene Artikel und fügt diese dem Graphen hinzu,
        sofern die Obergrenze an Knoten noch nicht erreicht ist.
        """
        if self.is_full():
            print("Maximallimit an Knoten wurde bereits überschritten.")
            return

        # Wir schätzen ganz grob ab, wie viele Threads wir maximal brauchen werden,
        # indem wir die Anzahl der noch verfügbaren Knoten durch die geschätzte
        # erwartete Anzahl an Verlinkungen pro Seite teilen.
        # Da der limitierende Faktor für die Verarbeitung der Download des Artikels
        # ist, können wir mit der Obergrenze an Threads großzügig sein, um die zur
        # Verfügung stehende Bandbreite gut zu nutzen.
        freeNodes = self.maxNodes - self.nodeCount
        maxThreads = min(max(1, freeNodes // 200), 100)
        threads = []

        while len(threads) < maxThreads and not self._openRefs.empty():
            ref = self._openRefs.get()
            # Eine Referenz suchen, die noch nicht abgearbeitet ist
            # und die Maximaldistanz nicht überschreitet.
            if ref.name in self._finishedNodes or ref.distance >= self.maxDepth:
                continue

            thread = DownloadThread(ref.url, ref.distance)
            thread.start()
            threads.append(thread)

        for t in threads:
            t.join()
            self.enqueue_articles(t.targets)
            self.insert(t.source, t.targets)

    def print_neighbors(self):
        """Gibt alle Nachbarn eines Knotens aus."""
        name = input("Name des Knotens: ")
        if name not in self.graph:
            print("Knoten nicht vorhanden.")
            return
        neighbors = ", ".join(x for x in self.graph[name])
        if not neighbors:
            print("Keine Nachbarn gefunden.")
        else:
            print("Nachbarn: " + neighbors)

    def print(self):
        """
        Gibt den Graphen in Textform aus. Zur Erhöhung der Lesbarkeit werden
        nur die Knoten ausgegeben, von denen aus weitere erreichbar sind.
        """
        for node in self.graph:
            # Alle verbundenen Knoten zu einem String zusammenfügen
            connections = ", ".join(self.get_neighbors(node))
            if not connections:
                continue

            # Mittels textwrap eine Liste schön formatierter Strings
            # erzeugen und ausgeben
            lines = textwrap.wrap(
                node + " -> " + connections,
                initial_indent="",
                subsequent_indent="        ",
                width=120,
            )
            for l in lines:
                print(l)

    def print_statistics(self):
        """
        Gibt einige Statistiken zum Graphen aus:
        Anzahl der Knoten und Kanten, Knoten mit maximalen Eingangs- und Ausgangsgrad
        und die Dichte des Graphen
        """
        maxInName, maxInDeg = self.maxInDegree
        maxOutName, maxOutDeg = self.maxOutDegree
        print(f"Anzahl der Knoten: {self.nodeCount}")
        print(f"Anzahl der Kanten: {self.edgeCount}")
        print("Knoten mit dem maximalen Eingangsgrad: ", end="")
        print(f"'{maxInName}' mit {maxInDeg} Verbindungen")
        print("Knoten mit dem maximalen Ausgangsgrad: ", end="")
        print(f"'{maxOutName}' mit {maxOutDeg} Verbindungen")
        print(f"Dichte des Graphen: {self.density}")

    def print_path(self):
        """Gibt den Pfad vom Ursprung zu einem gegebenen Knoten aus."""
        name = input("Name des Knotens: ")
        if name not in self.graph:
            print("Knoten nicht vorhanden.")
            return

        # Aus dem Breitensuchbaum zunächst den Eintrag für den gegebenen Knoten
        # suchen und die Distanz merken
        treeEntry = self.bfsTree[name]
        distance = treeEntry["distance"]

        # Sämtliche Elternknoten besuchen und diese zum Pfad hinzufügen.
        path = name
        currentEntry = treeEntry
        while currentEntry["parent"]:
            path = currentEntry["parent"] + " -> " + path
            currentEntry = self.bfsTree[currentEntry["parent"]]

        print(f"Distanz zum Ursprung: {distance}")
        print(f"Pfad: {path}")

    def get_neighbors(self, name):
        """Gibt die Nachbarn eines Knotens zurück."""
        if name not in self.graph:
            raise ValueError(f"Der Knoten {name} ist nicht vorhanden.")
        return self.graph[name]

    def convert_to_nx(self):
        """
        Konvertiert den Graphen zu einem NetworkX-Graphen,
        der zur Visualisierung verwendet werden kann.
        """
        # In diesem Fall machen wir den Import lokal, damit im Zweifelsfall der Rest
        # des Programms trotzdem noch funktioniert.
        try:
            import networkx as nx
        except ModuleNotFoundError:
            print("NetworkX scheint nicht installiert zu sein.")
            return None

        nxGraph = nx.DiGraph()
        nxGraph.add_nodes_from(self.graph)
        for start in self.graph:
            for end in self.graph[start]:
                nxGraph.add_edge(start, end)

        return nxGraph

    def breadth_first_search(self):
        """
        Führt eine Breitensuche auf dem Graphen durch
        und erzeugt einen Breitensuchbaum.
        """
        # Initialisierung: alle Knoten als unentdeckt und ohne Vater/Distanz markieren
        tree = {
            name: {"discovered": False, "distance": -1, "parent": None}
            for name in self.graph
        }
        # Ursprung des Graphen einreihen und die Distanz auf 0 setzen
        tree[self.origin]["distance"] = 0
        q = queue.Queue()
        q.put(self.origin)

        # Beginnen vom Ursprung aus alle noch nicht entdeckten benachbarten
        # Knoten besuchen, die Distanz sowie den Vater setzen und alle benachbarten
        # Knoten der Warteschlange hinzufügen.
        while not q.empty():
            current = q.get()
            for neighbor in self.get_neighbors(current):
                if not tree[neighbor]["discovered"]:
                    tree[neighbor]["distance"] = tree[current]["distance"] + 1
                    tree[neighbor]["parent"] = current
                    q.put(neighbor)
            tree[current]["discovered"] = True

        return tree

    def __repr__(self):
        return f"<WikiGraph origin='{self.origin}', nodes={self.nodeCount}>"
