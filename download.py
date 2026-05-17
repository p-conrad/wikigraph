"""
Contains the necessary functions to download a Wikipedia article,
process it further, and extract the relevant links from it.
"""

from collections import namedtuple
from threading import Thread
import xml.etree.ElementTree as ET
import re
import sys
import requests

# Wikipedia reference with article name, associated link, and the distance to the
# origin. The name can be used to add the connection to the graph, while the link
# can be used to search for further connections.
WikiRef = namedtuple("WikiRef", "name url distance")


def fix_html(html):
    """
    Replaces special characters such as '&auml;' in an HTML string and filters out
    scripts. The selection is limited to the symbols that ElementTree considers
    invalid syntax (especially umlauts and some control characters).
    The 'unescape' method from the 'html' module has a similar function,
    but it also replaces special characters, for example in links, which in turn
    are also considered invalid syntax by ElementTree.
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
    # Finally, we also remove the <script> tags.
    # The <script> tags are minefields because they often contain symbols that
    # ElementTree does not handle well, for example '&' characters in strings.
    return re.sub(r"<script.*?</script>", "", unescaped, re.MULTILINE)


def is_valid_article(title, href):
    """
    Determines whether a given article with a name and link is a valid article.
    Categories and other Wikipedia special pages are excluded here.
    """
    return (
        title is not None
        and not title.startswith("Category:")
        and not title.startswith("Special:")
        and not title.startswith("Wikipedia:")
        and not title.startswith("User:")
        and not title.startswith("Help:")
        and not title.startswith("Template:")
        and href is not None
        and href.startswith("/wiki/")
        and "File:" not in href
    )


def get_connected_articles(url, currentDistance=0):
    """
    Downloads a Wikipedia page and extracts all links to further
    articles from it. Returns the name of the retrieved article and a set of the
    reachable articles as WikiRef objects.
    """
    # Download the article and check for errors.
    req = requests.get(url, timeout=2)
    if req.status_code != 200:
        raise RuntimeError(
            f"Could not download the following URL:\n{url}\n"
            + f"HTTP status code: {req.status_code}"
        )

    # We use ElementTree to make it easier to search for tags in the downloaded
    # HTML document. To do so, we first 'repair' the text and then create the
    # ElementTree instance from it.
    try:
        fixed_text = fix_html(req.text)
        body = ET.fromstring(fixed_text).find("body")
    except ET.ParseError as e:
        # If ElementTree complains, we store the problematic page
        # and print the error so that we can inspect the faulty location.
        with open("debugfile.html", "w") as outfile:
            outfile.write(fixed_text)
        print(str(e))
        sys.exit(1)

    # Find the <div> with the article content so that we can exclude a whole range
    # of unnecessary links right away.
    # This <div> is a direct child of <body> and has the ID "content".
    divs = iter(body.findall("div"))
    while True:
        content = next(divs)
        if content.get("id") == "content":
            break

    # Extract the page title.
    currentTitle = content.find("h1").text

    # Search for the relevant links.
    refs = set()
    for link in content.iter("a"):
        href = link.get("href")
        title = link.get("title")

        if not is_valid_article(title, href):
            continue

        refs.add(WikiRef(title, "https://en.wikipedia.org" + href, currentDistance + 1))

    return currentTitle, refs


class DownloadThread(Thread):
    """A thread to download and process several articles in parallel."""

    def __init__(self, url, distance):
        Thread.__init__(self)
        self.url = url
        self.distance = distance

    def run(self):
        self.source, self.targets = get_connected_articles(self.url, self.distance)
