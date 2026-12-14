"""The Guide: the application, its modes, the bot styles and the poker terms.

One window for the whole application (``open_guide``), opened from the main
menu and from the **?** buttons next to the play styles. A tree of sections
on the left (V3.4.2: sections can hold sub-sections, such as the three pages
of poker terms), the selected page on the right. A page with sub-sections
lists them as links; a glossary page shows one card per term.
"""

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from backend.bots.factory import BOT_TYPES
from frontend.guide import (
    ARENA_MEASURE_NOTE,
    ARENA_MEASURES,
    BOT_GUIDES,
    MAX_LEVEL,
    SECTIONS,
    TRAITS,
    Section,
)
from frontend.guide_model import Term

WINDOW_SIZE = (1000, 680)
NAVIGATION_WIDTH = 240
BOT_COLUMNS = 2
TERM_COLUMNS = 2
KEY_ROLE = Qt.ItemDataRole.UserRole
DOT = "●"
EMPTY_COLOR = "#3a4352"


def paragraph(text: str, object_name: str = "guideText") -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.RichText)

    return label


def meter(level: int) -> str:
    """``level`` dots out of five: the empty ones are dimmed."""
    empty = DOT * (MAX_LEVEL - level)

    return f'{DOT * level}<span style="color: {EMPTY_COLOR}">{empty}</span>'


class BotCard(QFrame):
    """One play style: what it does, its meters and how to beat it."""

    def __init__(self, key: str) -> None:
        super().__init__()
        self.setObjectName("guideCard")
        guide = BOT_GUIDES[key]
        self.key = key

        name = QLabel(BOT_TYPES[key].label)
        name.setObjectName("guideCardName")
        nickname = QLabel(guide.nickname)
        nickname.setObjectName("hintText")

        meters = QGridLayout()
        meters.setHorizontalSpacing(12)
        meters.setVerticalSpacing(2)

        for row, (trait, level) in enumerate(zip(TRAITS, guide.traits, strict=True)):
            meters.addWidget(QLabel(trait), row, 0)
            dots = QLabel(meter(level))
            dots.setObjectName("guideMeter")
            dots.setTextFormat(Qt.TextFormat.RichText)
            dots.setToolTip(f"{level} / {MAX_LEVEL}")
            meters.addWidget(dots, row, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(6)
        layout.addWidget(name)
        layout.addWidget(nickname)
        layout.addWidget(paragraph(guide.portrait))
        layout.addLayout(meters)

        measures = ARENA_MEASURES.get(key)

        if measures is not None:
            vpip, pfr, aggression = measures
            layout.addWidget(
                paragraph(
                    f"In the Bot Arena: VPIP {vpip:.0f}%, PFR {pfr:.0f}%, "
                    f"AF {aggression:.1f}",
                    "hintText",
                )
            )

        layout.addWidget(paragraph(f"<b>How to beat it:</b> {guide.how_to_beat}"))
        layout.addStretch()


class TermCard(QFrame):
    """One glossary entry: the term, what it means, an example."""

    def __init__(self, term: Term) -> None:
        super().__init__()
        self.setObjectName("guideCard")
        self.term = term
        name = QLabel(term.name)
        name.setObjectName("guideTermName")
        name.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 12)
        layout.setSpacing(5)
        layout.addWidget(name)
        layout.addWidget(paragraph(term.text))

        if term.example:
            layout.addWidget(paragraph(f"→ {term.example}", "guideTermExample"))

        layout.addStretch()


class GuidePage(QScrollArea):
    """A section: its title, introduction and topics (or the bot cards, the
    term cards, or the links to its sub-sections)."""

    def __init__(
        self, section: Section, open_section: Callable[[str], None] | None = None
    ) -> None:
        super().__init__()
        self.section = section
        self.setObjectName("guidePage")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        content.setObjectName("guidePageContent")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(10)

        title = QLabel(section.title)
        title.setObjectName("guideTitle")
        layout.addWidget(title)
        layout.addWidget(paragraph(section.intro))

        for topic in section.topics:
            heading = QLabel(topic.title)
            heading.setObjectName("guideHeading")
            layout.addSpacing(6)
            layout.addWidget(heading)

            for text in topic.paragraphs:
                layout.addWidget(paragraph(text))

        self.links: dict[str, QPushButton] = {}
        """The buttons to the sub-sections, by key."""

        for child in section.children:
            layout.addSpacing(4)
            link = QPushButton(f"{child.title}  →")
            link.setObjectName("guideLink")
            link.setCursor(Qt.CursorShape.PointingHandCursor)

            if open_section is not None:
                link.clicked.connect(
                    lambda _checked=False, key=child.key: open_section(key)
                )

            self.links[child.key] = link
            layout.addWidget(link)

            if child.summary:
                layout.addWidget(paragraph(child.summary, "hintText"))

        self.term_cards: list[TermCard] = []

        for group in section.groups:
            heading = QLabel(group.title)
            heading.setObjectName("guideHeading")
            layout.addSpacing(8)
            layout.addWidget(heading)
            grid = QGridLayout()
            grid.setSpacing(10)

            for index, term in enumerate(group.terms):
                card = TermCard(term)
                self.term_cards.append(card)
                grid.addWidget(card, index // TERM_COLUMNS, index % TERM_COLUMNS)

            for column in range(TERM_COLUMNS):
                grid.setColumnStretch(column, 1)

            layout.addLayout(grid)

        self.bot_cards: list[BotCard] = []

        if section.key == "bots":
            layout.addLayout(self._bot_grid())

            if ARENA_MEASURE_NOTE:
                layout.addWidget(paragraph(ARENA_MEASURE_NOTE, "hintText"))

        layout.addStretch()
        self.setWidget(content)

    def _bot_grid(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setSpacing(12)

        for index, key in enumerate(BOT_TYPES):
            card = BotCard(key)
            self.bot_cards.append(card)
            grid.addWidget(card, index // BOT_COLUMNS, index % BOT_COLUMNS)

        return grid

    def show_bot(self, key: str) -> None:
        card = next((c for c in self.bot_cards if c.key == key), None)

        if card is not None:
            self.ensureWidgetVisible(card)


class GuideWindow(QWidget):
    """The guide, one page per section and sub-section."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Guide · Poker")
        self.resize(*WINDOW_SIZE)
        self.setObjectName("guideWindow")

        self.navigation = QTreeWidget()
        self.navigation.setObjectName("guideNavigation")
        self.navigation.setFixedWidth(NAVIGATION_WIDTH)
        self.navigation.setHeaderHidden(True)
        self.navigation.setIndentation(14)
        self.navigation.setRootIsDecorated(True)
        self.pages = QStackedWidget()
        self.page_by_key: dict[str, GuidePage] = {}
        self.item_by_key: dict[str, QTreeWidgetItem] = {}

        for section in SECTIONS:
            self._add(section, None)

        self.navigation.expandAll()
        self.navigation.currentItemChanged.connect(self._on_item_changed)
        self.navigation.setCurrentItem(self.item_by_key[SECTIONS[0].key])

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.navigation)
        layout.addWidget(self.pages, stretch=1)

    def _add(self, section: Section, parent: QTreeWidgetItem | None) -> None:
        item = QTreeWidgetItem([section.title])
        item.setData(0, KEY_ROLE, section.key)

        if parent is None:
            self.navigation.addTopLevelItem(item)
        else:
            parent.addChild(item)

        page = GuidePage(section, self.show_section)
        self.page_by_key[section.key] = page
        self.item_by_key[section.key] = item
        self.pages.addWidget(page)

        for child in section.children:
            self._add(child, item)

    def _on_item_changed(
        self, item: QTreeWidgetItem | None, _previous: QTreeWidgetItem | None
    ) -> None:
        if item is not None:
            self.pages.setCurrentWidget(self.page_by_key[item.data(0, KEY_ROLE)])

    @property
    def section_keys(self) -> list[str]:
        """Every page's key, in the tree's order."""
        return list(self.item_by_key)

    @property
    def current_section(self) -> str:
        page = self.pages.currentWidget()
        assert isinstance(page, GuidePage)

        return page.section.key

    def show_section(self, key: str, bot: str | None = None) -> None:
        """Show the page of ``key``; on the bot styles, scroll to ``bot``."""
        page = self.page_by_key[key]
        self.navigation.setCurrentItem(self.item_by_key[key])

        if bot is not None:
            page.show_bot(bot)


_window: GuideWindow | None = None


def open_guide(section: str = "welcome", bot: str | None = None) -> GuideWindow:
    """Show the guide (one window for the whole application) at ``section``."""
    global _window

    if _window is None:
        _window = GuideWindow()

    _window.show_section(section, bot)
    _window.show()
    _window.raise_()
    _window.activateWindow()

    return _window


def close_guide() -> None:
    """Close and forget the guide window (the application quits, tests)."""
    global _window

    if _window is not None:
        _window.close()
        _window.deleteLater()
        _window = None
