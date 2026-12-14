"""The building blocks of the Guide's pages (V3.4.2).

A **section** is a page of the guide: a title, an introduction and topics
(headings and paragraphs of simple rich text: <b>, <i>, tables). A section
can hold **sub-sections**, shown under it in the guide's tree, and **term
groups**: glossary entries shown as cards, one per term.
"""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Topic:
    """A heading and its paragraphs (simple rich text: <b>, <i>)."""

    title: str
    paragraphs: tuple[str, ...]


@dataclass(frozen=True)
class Term:
    """One glossary entry."""

    name: str
    """The term, with its abbreviation: "Under the gun (UTG)"."""
    text: str
    """What it means."""
    example: str = ""
    """A short example or a figure to remember."""


@dataclass(frozen=True)
class TermGroup:
    title: str
    terms: tuple[Term, ...]


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    intro: str
    topics: tuple[Topic, ...] = ()
    groups: tuple[TermGroup, ...] = ()
    """Glossary entries, shown as cards under a heading per group."""
    children: tuple["Section", ...] = ()
    """Sub-sections, shown under this one in the guide's tree."""
    summary: str = ""
    """One line about a sub-section, for its parent page's list."""

    @property
    def term_count(self) -> int:
        return sum(len(group.terms) for group in self.groups)


def table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """A small rich-text table, the first column aligned left."""

    def cells(values: Sequence[str], tag: str) -> str:
        return "".join(
            f'<{tag} align="{"left" if i == 0 else "center"}">{value}</{tag}>'
            for i, value in enumerate(values)
        )

    head = f'<tr style="color: #f2c14e">{cells(header, "th")}</tr>'
    body = "".join(f"<tr>{cells(row, 'td')}</tr>" for row in rows)

    return f'<table cellspacing="0" cellpadding="5">{head}{body}</table>'


def walk(sections: Sequence[Section]) -> list[Section]:
    """Every section and sub-section, parents first, in the tree's order."""
    found: list[Section] = []

    for section in sections:
        found.append(section)
        found.extend(walk(section.children))

    return found
