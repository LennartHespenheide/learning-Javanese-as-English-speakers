"""Minimal, dependency-free HTML tree builder for the Word/FrontPage-exported pages.

Word HTML leaves <p> and similar tags unclosed inside table cells, so an end tag
closes every element opened after the matching start tag.
"""
from html.parser import HTMLParser
import re

VOID = {"br", "img", "meta", "link", "hr", "input", "col", "area", "base", "param", "wbr"}
WS = re.compile(r"[\s ]+")


def clean(s: str) -> str:
    return WS.sub(" ", s or "").strip()


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag, attrs=None, parent=None):
        self.tag, self.attrs, self.children, self.parent = tag, dict(attrs or {}), [], parent

    # --- navigation -------------------------------------------------------
    def iter(self):
        yield self
        for c in self.children:
            if isinstance(c, Node):
                yield from c.iter()

    def find_all(self, tag):
        return [n for n in self.iter() if n.tag == tag]

    def ancestor(self, tag):
        p = self.parent
        while p is not None and p.tag != tag:
            p = p.parent
        return p

    def text(self):
        out = []
        for c in self.children:
            if isinstance(c, Node):
                if c.tag in ("script", "style"):
                    continue
                if c.tag == "br":
                    out.append(" ")
                out.append(c.text())
                if c.tag in ("p", "div", "li", "tr", "h1", "h2", "h3", "h4"):
                    out.append(" ")
            else:
                out.append(c)
        return "".join(out)

    def get(self, k, default=None):
        return self.attrs.get(k, default)


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)

    # Word conditional comments (<!--[if ...]>) are dropped automatically.


def parse_file(path) -> Node:
    raw = open(path, "rb").read()
    m = re.search(rb'charset=([\w-]+)', raw[:2000])
    enc = (m.group(1).decode() if m else "windows-1252").lower()
    if enc in ("iso-8859-1", "latin-1"):
        enc = "windows-1252"  # Word lies; smart quotes live in 0x80-0x9f
    b = _Builder()
    b.feed(raw.decode(enc, errors="replace"))
    b.close()
    return b.root
