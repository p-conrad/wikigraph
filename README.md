# Wikigraph

Final project from a university Python course completed in 2019 (grade: 1.0).

Wikigraph recursively builds a directed Wikipedia article graph from a start article. It explores linked pages until a configurable depth or node limit is reached, then provides graph statistics, shortest-path queries, and optional visualization.

The codebase contains extensive comments and documentation because this was an explicit requirement of the original graded submission.

## Current Status

This project is currently not operational against live Wikipedia.
Automated HTTP access has become heavily restricted, and requests are often blocked.

The repository is intentionally published in its current state as a portfolio showcase until a robust alternative data access strategy is implemented.

## Features

- CLI configuration via argparse for key parameters (start article URL, maximum number of nodes, maximum depth)
- Random suggested start article when no URL is provided
- Parallel page processing via multiple threads
- Graph statistics:
	- number of nodes and edges
	- node with maximum out-degree
	- node with maximum in-degree
	- graph density
- Neighbor lookup for any node
- Breadth-first search tree for shortest-path discovery from the origin article
- Optional graph visualization with networkx and matplotlib
- Readable terminal output formatting for graph inspection
- Directed graph representation based on adjacency sets

## Setup

### Option 1: uv (recommended)

```bash
uv sync
uv run python main.py
```

### Option 2: pip and virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
python main.py
```

## Usage

Run the program with an optional start URL:

```bash
python main.py "https://en.wikipedia.org/wiki/Python_(programming_language)"
```

Available CLI arguments:

- URL: optional Wikipedia start article
- `-k`, `--maxnodes`: maximum number of graph nodes (default: 500)
- `-d`, `--maxdepth`: maximum graph depth (default: 10)

After startup, the interactive menu supports:

- printing the graph
- listing neighbors of a node
- printing graph statistics
- printing the path from the origin to a selected node
- drawing the graph (if visualization dependencies are installed)

## Technical Notes

- The crawler filters Wikipedia special pages (for example Category, Special, User, Help, Template, and File pages).
- The graph is directed because links are tracked from source article to referenced article.
- If networkx or matplotlib are missing, the program continues without visualization.

## License

This project is licensed under the MIT License.
See the LICENSE file for details.