"""
Contains functions for representing and building the Wikipedia graph.
"""

import queue
import textwrap
from functools import reduce
from download import get_connected_articles, DownloadThread


class WikiGraph:
    """The class that represents the Wikipedia graph."""

    def __init__(self, startURL, maxNodes, maxDepth):
        """
        Initializes the graph with a start URL.
        Starting from it, all connected articles are first searched
        and the connections are added to the graph. In addition, the name of the
        origin is stored.
        """
        # The wiki graph is stored as an adjacency list, where a node is identified
        # by the title of the article. The list is a dictionary whose keys are the
        # nodes and whose values are sets of the articles connected to that node.
        # The graph is directed because linking only happens in one direction.
        self.graph = dict()
        # We also store a set of the articles that have already been processed in
        # order to avoid processing them more than once.
        self._finishedNodes = set()
        # The articles not yet visited are stored in a queue
        # and processed there one after another.
        self._openRefs = queue.Queue()

        # Store the limits.
        self.maxNodes = maxNodes
        self.maxDepth = maxDepth

        # Retrieve the name of the first article and the articles connected to it,
        # insert the connections into the graph, and add the connected articles to
        # the queue.
        firstSource, firstTargets = get_connected_articles(startURL, 0)
        self.insert(firstSource, firstTargets)
        self.origin = firstSource
        self.enqueue_articles(firstTargets)

        # Extend the graph as long as the limit has not yet been reached or
        # exceeded. If the list of still-open articles is empty, then there are no
        # more articles left that do not exceed the maximum distance, so we are
        # also finished at this point.
        while not self.is_full() and not self._openRefs.empty():
            self.explore()

        # Create and store the breadth-first search tree.
        self.bfsTree = self.breadth_first_search()

    @property
    def nodeCount(self):
        """Returns the number of nodes contained in the graph."""
        return len(self.graph)

    @property
    def edgeCount(self):
        """Returns the number of edges contained in the graph."""
        return reduce(lambda acc, key: acc + len(self.graph[key]), self.graph, 0)

    @property
    def maxOutDegree(self):
        """Returns the name and degree of the node with the maximum out-degree."""
        resultDegree = 0
        # Iterate over all nodes and return the one with the longest adjacency list.
        for node in self.graph:
            if len(self.graph[node]) > resultDegree:
                resultDegree = len(self.graph[node])
                resultName = node
        return resultName, resultDegree

    @property
    def maxInDegree(self):
        """Returns the name and degree of the node with the maximum in-degree."""
        # Iterate over the adjacency list of all nodes and increment the value for
        # each occurrence of a node in a list.
        inDegrees = {node: 0 for node in self.graph}
        for start in self.graph:
            for end in self.graph[start]:
                inDegrees[end] += 1

        return max(inDegrees.items(), key=lambda x: x[1])

    @property
    def density(self):
        """Returns the density of the graph."""
        return self.edgeCount / (self.nodeCount * (self.nodeCount - 1))

    def is_full(self):
        """Determines whether the maximum number of nodes has already been reached."""
        return self.nodeCount >= self.maxNodes

    def insert(self, source, targets):
        """
        Adds a set of connections to a graph.
        Here, 'source' is the name of the article from which the connection
        originates, and 'targets' is the list of connected articles as WikiRef
        objects.
        """
        # If the article does not yet exist as a node in the graph,
        # we first insert it as a key with an empty adjacency list.
        # If the graph is already full, we stop. In that case, the found
        # connections are lost permanently.
        if source not in self.graph:
            if self.is_full():
                return
            self.graph[source] = set()

        for t in targets:
            # The same also applies to the connected articles.
            # If the graph is full, we limit ourselves to adding
            # connections between nodes that already exist.
            if t.name not in self.graph:
                if self.is_full():
                    continue
                self.graph[t.name] = set()

            # Add the connection to the graph.
            self.graph[source].add(t.name)

        # Mark the current article as processed.
        self._finishedNodes.add(source)

    def enqueue_articles(self, refs):
        """Adds articles not yet processed to the queue."""
        for ref in refs:
            self._openRefs.put(ref)

    def explore(self):
        """
        Explores further connected articles and adds them to the graph,
        provided the upper limit on nodes has not yet been reached.
        """
        if self.is_full():
            print("The maximum node limit has already been exceeded.")
            return

        # We estimate very roughly how many threads we will need at most by
        # dividing the number of still-available nodes by the estimated expected
        # number of links per page.
        # Since the limiting factor for processing is downloading the article,
        # we can be generous with the upper bound on threads to make good use of
        # the available bandwidth.
        freeNodes = self.maxNodes - self.nodeCount
        maxThreads = min(max(1, freeNodes // 200), 100)
        threads = []

        while len(threads) < maxThreads and not self._openRefs.empty():
            ref = self._openRefs.get()
            # Look for a reference that has not yet been processed
            # and does not exceed the maximum distance.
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
        """Prints all neighbors of a node."""
        name = input("Name of the node: ")
        if name not in self.graph:
            print("Node not found.")
            return
        neighbors = ", ".join(x for x in self.graph[name])
        if not neighbors:
            print("No neighbors found.")
        else:
            print("Neighbors: " + neighbors)

    def print(self):
        """
        Prints the graph in text form. To improve readability,
        only the nodes from which others can be reached are printed.
        """
        for node in self.graph:
            # Join all connected nodes into a single string.
            connections = ", ".join(self.get_neighbors(node))
            if not connections:
                continue

            # Generate and print a list of nicely formatted strings
            # by means of textwrap.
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
        Prints some statistics about the graph:
        the number of nodes and edges, the nodes with maximum in-degree and
        out-degree, and the density of the graph.
        """
        maxInName, maxInDeg = self.maxInDegree
        maxOutName, maxOutDeg = self.maxOutDegree
        print(f"Number of nodes: {self.nodeCount}")
        print(f"Number of edges: {self.edgeCount}")
        print("Node with the maximum in-degree: ", end="")
        print(f"'{maxInName}' with {maxInDeg} connections")
        print("Node with the maximum out-degree: ", end="")
        print(f"'{maxOutName}' with {maxOutDeg} connections")
        print(f"Density of the graph: {self.density}")

    def print_path(self):
        """Prints the path from the origin to a given node."""
        name = input("Name of the node: ")
        if name not in self.graph:
            print("Node not found.")
            return

        # First find the entry for the given node in the breadth-first search tree
        # and store the distance.
        treeEntry = self.bfsTree[name]
        distance = treeEntry["distance"]

        # Visit all parent nodes and add them to the path.
        path = name
        currentEntry = treeEntry
        while currentEntry["parent"]:
            path = currentEntry["parent"] + " -> " + path
            currentEntry = self.bfsTree[currentEntry["parent"]]

        print(f"Distance to the origin: {distance}")
        print(f"Path: {path}")

    def get_neighbors(self, name):
        """Returns the neighbors of a node."""
        if name not in self.graph:
            raise ValueError(f"The node {name} was not found.")
        return self.graph[name]

    def convert_to_nx(self):
        """
        Converts the graph to a NetworkX graph
        that can be used for visualization.
        """
        # In this case, we perform the import locally so that, if necessary, the
        # rest of the program can still work.
        try:
            import networkx as nx
        except ModuleNotFoundError:
            print("NetworkX does not appear to be installed.")
            return None

        nxGraph = nx.DiGraph()
        nxGraph.add_nodes_from(self.graph)
        for start in self.graph:
            for end in self.graph[start]:
                nxGraph.add_edge(start, end)

        return nxGraph

    def breadth_first_search(self):
        """
        Performs a breadth-first search on the graph
        and creates a breadth-first search tree.
        """
        # Initialization: mark all nodes as undiscovered and without parent/distance.
        tree = {
            name: {"discovered": False, "distance": -1, "parent": None}
            for name in self.graph
        }
        # Enqueue the origin of the graph and set the distance to 0.
        tree[self.origin]["distance"] = 0
        q = queue.Queue()
        q.put(self.origin)

        # Starting from the origin, visit all adjacent nodes that have not yet been
        # discovered, set the distance and the parent, and add all adjacent nodes
        # to the queue.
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
