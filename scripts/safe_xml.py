#!/usr/bin/env python3
"""A small XML tree for the caller's manifests, POM files and test results.

The files come from a caller repository or from a downloaded artifact, so a
document type or an entity declaration is refused. Only the standard library is
used: these scripts run on a caller's runner with its plain Python.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from xml.parsers import expat


class BadXml(ValueError):
    """The bytes are not XML this reader accepts."""


@dataclass
class Element:
    """One element: a `namespace name` tag, its attributes, text and children."""

    tag: str
    attrib: dict[str, str]
    text: str = ""
    children: list[Element] = field(default_factory=list)

    @property
    def name(self) -> str:
        """The tag without its namespace."""
        return self.tag.rsplit(" ", 1)[-1]

    def findall(self, name: str) -> list[Element]:
        """Direct children with this local name."""
        return [child for child in self.children if child.name == name]

    def value(self, name: str) -> str:
        """The stripped text of the first child with this name, or empty."""
        found = self.findall(name)
        return found[0].text.strip() if found else ""


def _refuse(*_args: object) -> None:
    raise BadXml("a document type or an entity declaration is not accepted")


def parse(data: bytes) -> Element:
    """Return the root element of an XML document."""
    top = Element("", {})
    stack = [top]

    def start(tag: str, attributes: dict[str, str]) -> None:
        element = Element(tag, attributes)
        stack[-1].children.append(element)
        stack.append(element)

    def end(_tag: str) -> None:
        stack.pop()

    def text(chunk: str) -> None:
        stack[-1].text += chunk

    parser = expat.ParserCreate(namespace_separator=" ")
    parser.StartDoctypeDeclHandler = _refuse
    parser.EntityDeclHandler = _refuse
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = text
    try:
        parser.Parse(data, True)
    except expat.ExpatError as exc:
        raise BadXml(str(exc)) from exc
    return top.children[0]
