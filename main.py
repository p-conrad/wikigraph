#!/usr/bin/env python
"""
Contains the main program to query the input arguments,
build the graph, display the main menu, and draw the graph.
"""

import argparse
import random
import sys
from collections import namedtuple
from wikigraph import WikiGraph

# We use this tuple to describe the available actions.
# 'call' is a callable that expects no parameters.
Action = namedtuple("Action", "call description")


def request_URL():
    """
    Requests a URL from the user and suggests a random
    interesting article.
    """
    EXAMPLES = [
        ("History of London", "https://en.wikipedia.org/wiki/History_of_London"),
        ("Earth Hour", "https://en.wikipedia.org/wiki/Earth_Hour"),
        ("Jena", "https://en.wikipedia.org/wiki/Jena"),
        ("Toothpaste", "https://en.wikipedia.org/wiki/Toothpaste"),
        (
            "Weimar Republic",
            "https://en.wikipedia.org/wiki/Weimar_Republic",
        ),
        (
            "Python (programming language)",
            "https://en.wikipedia.org/wiki/Python_(programming_language)",
        ),
        (
            "Wandering Rocks",
            "https://en.wikipedia.org/wiki/Wandering_Rocks",
        ),
        ("Bonsai Kitten", "https://en.wikipedia.org/wiki/Bonsai_Kitten"),
        ("Barack Obama", "https://en.wikipedia.org/wiki/Barack_Obama"),
        (
            "Human spaceflight",
            "https://en.wikipedia.org/wiki/Human_spaceflight",
        ),
    ]
    example = random.choice(EXAMPLES)
    url = input(f"Enter the URL of the start article [{example[0]}]: ")
    if not url:
        url = example[1]
    return url


def draw(graph):
    """Draws the graph with the help of NetworkX."""
    try:
        import networkx as nx
        import matplotlib.pyplot as plt
    except ModuleNotFoundError as e:
        print("One of the required modules was not found.")
        print("Error message: " + str(e))
        return

    def to_name_list(tupleList):
        """
        Creates a list containing only the names from a list
        of tuples (name, degree).
        """
        return list(map(lambda x: x[0], tupleList))

    nxg = graph.convert_to_nx()
    # We try to display the graph in layers. To preserve readability at least a
    # little, we place the node with the highest out-degree in the center, all
    # further nodes with higher out-degrees (>=1) in the second layer, and
    # distribute the rest across a third and fourth layer. For this, we use
    # NetworkX functions to sort the nodes by out-degree.
    outdegreeSorted = sorted(nxg.out_degree(), key=lambda x: x[1], reverse=True)
    firstShell = to_name_list(outdegreeSorted[:1])
    secondShell = to_name_list(list(filter(lambda x: x[1] >= 1, outdegreeSorted[1:])))
    # One third of the remainder goes into the third layer, the other two into
    # the fourth layer.
    rest = list(filter(lambda x: x[1] < 1, outdegreeSorted[1:]))
    thirdShell = to_name_list(rest[: len(rest) // 3])
    fourthShell = to_name_list(rest[len(rest) // 3 :])

    # For very small graphs, some of the layers may be empty.
    # In that case, we have to omit them.
    shells = []
    for s in [firstShell, secondShell, thirdShell, fourthShell]:
        if s:
            shells.append(s)

    # Draw and display the graph.
    nx.draw_shell(nxg, nlist=shells, node_size=35, node_color="blue", with_labels=True)
    plt.show()


def menu(graph):
    """Displays the main menu and prompts for user input."""
    validActions = {
        "O": Action(graph.print, "Output the graph information"),
        "N": Action(graph.print_neighbors, "Find the neighbors of a node"),
        "S": Action(graph.print_statistics, "Display statistics for the graph"),
        "P": Action(graph.print_path, "Find the path to a node in the graph"),
        "D": Action(lambda: draw(graph), "Draw the graph"),
        "Q": Action(sys.exit, "Quit the program."),
    }
    while True:
        print("")
        print("--------------------")
        print(" M A I N   M E N U ")
        print("--------------------")

        for shortcut, action in validActions.items():
            print("[{}] {}".format(shortcut, action.description))

        selection = input("Selection: ").upper()
        if selection in validActions:
            print("")
            validActions[selection].call()
        else:
            print("Invalid input.")


def main():
    """
    Main function that creates the ArgumentParser, requests the start URL,
    builds the graph, and then passes control to 'menu'.
    """

    parser = argparse.ArgumentParser(
        description="Creates a Wikipedia graph starting from a start article"
    )
    parser.add_argument(
        "URL",
        type=str,
        help="Address of the Wikipedia article from which to start",
        nargs="?",
    )
    parser.add_argument(
        "-k",
        "--maxnodes",
        type=int,
        default=500,
        help="Limit for the number of nodes in the graph (default: 500)",
    )
    parser.add_argument(
        "-d",
        "--maxdepth",
        type=int,
        default=10,
        help="Maximum depth of the graph (default: 10)",
    )

    args = parser.parse_args()

    if args.URL is None:
        args.URL = request_URL()
    graph = WikiGraph(args.URL, args.maxnodes, args.maxdepth)

    menu(graph)


if __name__ == "__main__":
    main()
