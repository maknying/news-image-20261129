#!/usr/bin/env python3
"""The World in One Page, 29 November 2026.

Renders a 1024x1024 newspaper front page summing up 29 November 2026 in
exactly 45 verified stories, drawn with a hand-built 5x7 bitmap font and a
from-scratch PNG encoder. Pure Python 3 standard library only: no network,
no external fonts, no timestamps, no randomness -- two runs write byte
identical files.

Usage: python3 main.py
Writes entry.png to $MAKEFUN_OUTPUT_DIR, or ./out/entry.png when unset.
"""

import hashlib
import os
import struct
import sys
import zlib

# --------------------------------------------------------------------------
# 5x7 bitmap font, hand drawn for this program.
# Every glyph is 7 rows of 5 pixels ("1" = ink, "0" = paper).
# --------------------------------------------------------------------------

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "10110", "11001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
}

# Pre-encode each glyph row into a 5-bit mask for fast drawing.
_GLYPHS = {}
for _ch, _rows in FONT.items():
    _GLYPHS[_ch] = tuple(int(_r, 2) for _r in _rows)
_FALLBACK = _GLYPHS["?"]

CHAR_ADVANCE = 6  # glyph cell width (5 px glyph + 1 px gap), in font units


def text_width(text, scale):
    """Pixel width of text at the given scale (no trailing gap)."""
    if not text:
        return 0
    return len(text) * CHAR_ADVANCE * scale - scale


def wrap_text(text, max_width, scale):
    """Greedy word wrap. Returns a list of lines, each fitting max_width."""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if text_width(trial, scale) <= max_width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


# --------------------------------------------------------------------------
# Pixel canvas (RGB) and from-scratch PNG encoder.
# --------------------------------------------------------------------------

PAPER = (247, 243, 232)
INK = (18, 18, 18)
RED = (178, 34, 34)
GOLD = (198, 158, 46)
GREY = (110, 105, 95)
BAR = (16, 16, 16)

W = 1024
H = 1024


class Canvas:
    def __init__(self, width, height, color):
        self.w = width
        self.h = height
        self.buf = bytearray(width * height * 3)
        r, g, b = color
        self.buf[0::3] = bytes([r]) * (width * height)
        self.buf[1::3] = bytes([g]) * (width * height)
        self.buf[2::3] = bytes([b]) * (width * height)

    def set_pixel(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            span = x1 - x0
            self.buf[base:base + span * 3] = bytes((r, g, b)) * span

    def hline(self, x, y, w, color, thick=1):
        self.fill_rect(x, y, w, thick, color)

    def rect(self, x, y, w, h, color, thick=1):
        self.fill_rect(x, y, w, thick, color)
        self.fill_rect(x, y + h - thick, w, thick, color)
        self.fill_rect(x, y, thick, h, color)
        self.fill_rect(x + w - thick, y, thick, h, color)

    def draw_glyph(self, x, y, ch, scale, color):
        rows = _GLYPHS.get(ch, _FALLBACK)
        for ry, bits in enumerate(rows):
            for rx in range(5):
                if bits & (1 << (4 - rx)):
                    self.fill_rect(
                        x + rx * scale, y + ry * scale, scale, scale, color
                    )

    def draw_text(self, x, y, text, scale, color, bold=False):
        cx = x
        for ch in text:
            self.draw_glyph(cx, y, ch, scale, color)
            if bold:
                self.draw_glyph(cx + 1, y, ch, scale, color)
            cx += CHAR_ADVANCE * scale
        return cx

    def draw_text_centered(self, cx, y, text, scale, color, bold=False):
        x = cx - text_width(text, scale) // 2
        self.draw_text(x, y, text, scale, color, bold=bold)
        return x


def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(canvas):
    """Encode the canvas as a PNG (8-bit RGB, filter 0, fixed level)."""
    raw = bytearray()
    row_bytes = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        start = y * row_bytes
        raw += canvas.buf[start:start + row_bytes]
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


# --------------------------------------------------------------------------
# The 45 verified stories (from SOURCES.md). Headline in caps, body in
# sentence case. Facts were checked against the original reporting.
# --------------------------------------------------------------------------

LEAD = (
    "SPAIN VOTES AS FAR RIGHT EYES POWER",
    "Spain votes today: PM Pedro Sanchez seeks another term against a "
    "conservative coalition with far-right Vox - the far right's first "
    "taste of national government since Franco died in 1975. Polls "
    "09:00-20:00; 176 of 350 seats.",
)

# (section, headline, body)
SECTIONS = [
    ("UNITED STATES", [
        ("5.0 QUAKE RATTLES LOS ANGELES",
         "A magnitude 5.0 earthquake struck 6 km west of Manhattan Beach "
         "on Saturday morning; smoke was seen from Chevron's El Segundo "
         "refinery. USGS reported no immediate injuries."),
        ("HACKERS BREACH AIR FORCE CLOUD",
         "Hackers breached the Air Force's flagship Cloud One computing "
         "platform, possibly exposing tactical, personnel and logistics "
         "data; US Cyber Command is assessing the damage."),
        ("HOUSE REVOLT FORCES EPSTEIN VOTE",
         "Rep. Thomas Massie's discharge petition for the Epstein Files "
         "Transparency Act II reached 218 signatures, forcing a recorded "
         "House vote when Congress returns from recess."),
        ("IOWA BLAST: NO LEAD IN WATER",
         "The EPA found no lead contamination in drinking water after the "
         "Iowa explosion; environmental tests continue."),
        ("GRANDMOTHER SUES OVER AI MIX-UP",
         "A Tennessee grandmother sued police for $10 million, saying AI "
         "facial recognition mistook her for a North Dakota bank thief, "
         "leading to six months in jail and the loss of her home and car."),
        ("MESSI'S MIAMI OUT OF PLAYOFFS",
         "Defending champions Inter Miami were knocked out of the MLS Cup "
         "playoffs on Saturday."),
        ("SPURS RALLY PAST LAKERS IN NBA CUP",
         "San Antonio rallied to beat the Los Angeles Lakers and advance "
         "in the NBA Cup on Saturday."),
        ("PILOT ASKS TOP COURT FOR SEAPLANE",
         "An Alaska pilot asked the US Supreme Court to return his "
         "seaplane, seized after beer was found in a passenger's cargo."),
        ("US DISABLES SHIP AT IRAN BLOCKADE",
         "US forces struck and disabled a commercial vessel in the Gulf of "
         "Oman that refused to comply with the naval blockade of Iranian "
         "ports."),
    ]),
    ("RUSSIA & UKRAINE", [
        ("ZELENSKY WARNS OF NEW MASS STRIKE",
         "President Zelensky warned Russia is preparing a new mass strike "
         "within days, the second such warning that week, targeting energy "
         "and life-support systems as winter closes in."),
        ("RUSSIAN DRONE ATTACK KILLS WOMAN",
         "Russian drones attacked Kyiv on 28 November, killing one woman "
         "and injuring five, damaging buildings in the Shevchenkivskyi "
         "and Solomianskyi districts."),
        ("UKRAINE HITS 11 RUSSIAN REGIONS",
         "Ukraine's long-range drone campaign struck Russian energy "
         "infrastructure across 11 regions in one week, including a "
         "repeat hit on the Novoshakhtinsk refinery."),
        ("IAEA SEEKS NINTH ZAPORIZHZHIA TRUCE",
         "The IAEA is working with Russia and Ukraine on a new local "
         "ceasefire to repair external power lines at Zaporizhzhia "
         "nuclear plant after the 28th outage since the war began."),
        ("EU PROPOSES 22ND SANCTIONS PACKAGE",
         "The European Commission proposed a 22nd sanctions package on "
         "Russia, targeting about 60 more banks for SWIFT exclusion plus "
         "crypto and visa curbs."),
        ("BRAZILIANS DUPED INTO FIGHTING",
         "Lured by high salaries, some Brazilians were duped into "
         "fighting for Russia in Ukraine, The New York Times reports."),
    ]),
    ("CHINA", [
        ("CHINA DRILLS RATTLE TAIWAN",
         "China held large unannounced drills across the western Pacific "
         "and around Taiwan in early November, massing more than 100 "
         "vessels at the peak; Taipei called it 'silent intimidation'."),
        ("CHINA TESTS FLOATING BRIDGE",
         "The PLA is staging a weeks-long amphibious drill in Dacheng "
         "Bay, Fujian, linking civilian vessels into an 800 m floating "
         "bridge 280 km from Taiwan."),
        ("TAIPEI STAYS WITH OPPOSITION KMT",
         "Taiwan's ruling DPP lost its bid to reclaim the Taipei mayor's "
         "office as the KMT retained the capital and New Taipei."),
        ("CHINA STOCKS SURGE MOST IN YEARS",
         "Chinese stocks notched their biggest gains in more than two "
         "years - Shanghai +3.7%, CSI300 +4.2% - after Beijing vowed a "
         "bigger role for state-backed 'national team' investors."),
        ("NVIDIA HALTS AI SERVER SHIPMENTS",
         "Nvidia has reportedly paused shipments of AI servers to four "
         "Asian countries over fears the chips could reach China, after "
         "new US export controls."),
        ("BEIJING TO HOST APEC SUMMIT",
         "China hosts the APEC leaders' summit in Shenzhen next week, "
         "where Presidents Trump and Xi are expected to meet for the "
         "third time this year."),
    ]),
    ("INDONESIA", [
        ("PRABOWO: HUNDREDS OF FIRMS PROBED",
         "President Prabowo said police and the Attorney General's Office "
         "are investigating hundreds of corporations over forest and land "
         "fires; he also said the economy grew 5.47% in Q3 2026."),
        ("INDONESIA ENTERS CPTPP TALKS",
         "Indonesia has been accepted to begin accession negotiations for "
         "the CPTPP trade pact, with Australia to lead the process; talks "
         "could take about two years."),
        ("INDONESIA ANSWERS US AI CHIP CURBS",
         "Jakarta laid out a three-part response to new US AI chip export "
         "controls: interagency coordination, tougher data-centre "
         "oversight and direct talks with Washington."),
        ("DANANTARA PAID RP567.2 TRILLION",
         "The Danantara ecosystem contributed Rp567.2 trillion in tax "
         "payments in 2025, nearly a quarter of the country's total tax "
         "revenue."),
        ("PRABOWO: STRAITS RIVAL HORMUZ",
         "President Prabowo said Indonesia's waterways are as "
         "strategically important as the Strait of Hormuz for the global "
         "economy."),
        ("ECOLOGICAL REPENTANCE TREES",
         "The Environment Ministry launched a tree-planting drive in "
         "Magetan for Indonesia Tree Planting Day 2026."),
    ]),
    ("EUROPE", [
        ("UK NET MIGRATION FALLS TO 77,000",
         "UK net migration fell to 77,000 in the year to June 2026, its "
         "lowest since 1997 outside the pandemic, down from a 2023 peak "
         "near one million."),
        ("UK PUBLISHES EU RESET DEAL DETAILS",
         "London published the legal texts of PM Andy Burnham's new EU "
         "cooperation package: shared food standards, linked emissions "
         "trading and a youth mobility scheme."),
        ("EIGHT DEAD ON MIGRANT BOAT",
         "At least eight migrants were found dead when a boat carrying "
         "about 100 people was rescued near El Hierro; a record 2,100 "
         "arrivals reached the Canaries in one day on 25 Nov."),
        ("VIGILANTES FUEL FRANCE UNREST",
         "Far-right vigilantes have inflamed France's unrest, officials "
         "say, as street tensions continue."),
        ("PUIGDEMONT TO END NINE YEARS IN EXILE",
         "Carles Puigdemont will return to Spain on 12 December, ending "
         "nearly a decade of self-imposed exile in Belgium, after Spain's "
         "Supreme Court shelved the case against him."),
    ]),
    ("MIDDLE EAST", [
        ("NETANYAHU OFFERS PM CHAIR",
         "PM Benjamin Netanyahu proposed a unity government in which "
         "rival Gadi Eisenkot would serve as prime minister first, under "
         "a rotation deal; talks set for 29 November."),
        ("SAUDI STOPS HOUTHI MISSILE AT RIYADH",
         "Saudi air defences intercepted a Houthi cruise missile "
         "targeting Riyadh, as the Houthis claimed attacks on the airport "
         "and energy sites."),
        ("ISRAELI STRIKE KILLS TWO MSF STAFF",
         "An Israeli strike near an MSF clinic in Gaza City killed two of "
         "its watchmen on Friday; MSF says 17 of its colleagues have now "
         "been killed in Gaza."),
        ("AIRSTRIKES WOUND 15 IN SANAA",
         "An airstrike in Yemen's capital Sanaa early Saturday wounded at "
         "least 15 people, the Houthis said; another strike hit a power "
         "plant in a Red Sea port city."),
        ("EGYPT TANKER BLAST KILLS 31",
         "A fuel tanker explosion in Cairo killed 31 people and set 27 "
         "vehicles ablaze; officials detained the driver."),
        ("IRAN TRUCKER STRIKE ENTERS SIXTH DAY",
         "Iran's trucker strike entered its sixth day, triggered by high "
         "fuel prices and rampant inflation."),
    ]),
    ("REST OF THE WORLD", [
        ("AFGHAN SCHOOL BLAST KILLS SEVEN",
         "An explosion near a school in Afghanistan's Kunar province "
         "killed at least seven students and injured up to 99 others on "
         "Saturday; officials blamed a mining explosives depot."),
        ("NEW ZEALAND VOTE ENDS IN DEADLOCK",
         "New Zealand's ruling coalition fell short of a majority, "
         "leaving a centrist outsider as kingmaker."),
        ("ALCARAZ FIRES SPAIN INTO CUP FINAL",
         "Carlos Alcaraz beat Arthur Fery 6-2, 6-1 in Bologna as Spain "
         "swept Great Britain 2-0 to reach the Davis Cup final against "
         "holders Italy."),
        ("GUKESH-SINDAROV DEADLOCKED AT 2-2",
         "Gukesh held a draw in game 4 against Javokhir Sindarov, "
         "leaving their match level at 2-2."),
        ("MYANMAR AIRSTRIKES KILL OVER 35",
         "Myanmar military airstrikes from a school to a wedding house "
         "left over 35 civilians dead."),
        ("INDIA REDRAWS SEATS OF 97 MPS",
         "Lok Sabha seats of 97 MPs changed as the DMK backed the "
         "delimitation bill in parliament."),
    ]),
]

NUMBERS = [
    "5.0 LA quake",
    "218 Epstein vote signatures",
    "77,000 UK net migration",
    "2,100 Canaries arrivals in a day",
    "800 m floating bridge",
    "60 banks face SWIFT cut",
    "97 MPs' seats redrawn",
    "5.47% Indonesia growth",
]

MASTHEAD = "THE WORLD IN ONE PAGE"
DATELINE = "SUNDAY, 29 NOVEMBER 2026  |  45 STORIES FROM SEVEN REGIONS  |  ONE PAGE, THE WHOLE WORLD"
FOOTER = "Sources: Reuters, AP, BBC, AFP, NYT, ANTARA, The Hindu, ATP, USGS  |  Compiled 29 November 2026"


def trim_body(body, limit):
    """Shorten a body to at most `limit` chars at a word boundary."""
    if len(body) <= limit:
        return body
    cut = body[:limit].rsplit(" ", 1)[0]
    return cut + "..."


# --------------------------------------------------------------------------
# Column flow layout. Stories flow in order down each column; a section
# header never strands at the bottom of a column. If the 44 stories do
# not fit in four columns, bodies are shortened and the layout retries.
# --------------------------------------------------------------------------

COL_COUNT = 4
COL_GUTTER = 12
CONTENT_X0 = 24
CONTENT_X1 = 1000
COL_BOTTOM = 992
HEADLINE_SCALE = 2
HEADLINE_LEAD = 14
BODY_SCALE = 1
BODY_LEAD = 8
STORY_GAP = 6
HEADER_H = 12


def column_width():
    total = CONTENT_X1 - CONTENT_X0
    return (total - COL_GUTTER * (COL_COUNT - 1)) // COL_COUNT


def column_xs():
    w = column_width()
    return [CONTENT_X0 + i * (w + COL_GUTTER) for i in range(COL_COUNT)]


def measure_story(headline, body, col_w):
    hl_lines = wrap_text(headline, col_w, HEADLINE_SCALE)
    body_lines = wrap_text(body, col_w, BODY_SCALE)
    height = (
        len(hl_lines) * HEADLINE_LEAD
        + 2
        + len(body_lines) * BODY_LEAD
        + STORY_GAP
    )
    return hl_lines, body_lines, height


def flow_columns(body_limit, col_top):
    """Lay out all stories into columns. Returns a list of placed blocks
    (kind, x, y, payload) or None when the stories overflow the columns."""
    col_w = column_width()
    xs = column_xs()
    blocks = []
    col = 0
    y = col_top
    for section, stories in SECTIONS:
        # A section header must fit together with the first story that
        # follows it; otherwise move both to the next column.
        first_hl, first_body, first_h = measure_story(
            stories[0][0], trim_body(stories[0][1], body_limit), col_w
        )
        if y + HEADER_H + first_h > COL_BOTTOM:
            col += 1
            y = col_top
            if col >= COL_COUNT:
                return None
        blocks.append(("header", xs[col], y, section))
        y += HEADER_H
        for headline, body in stories:
            hl_lines, body_lines, h = measure_story(
                headline, trim_body(body, body_limit), col_w
            )
            if y + h > COL_BOTTOM:
                col += 1
                y = col_top
                if col >= COL_COUNT:
                    return None
                # The header moves with the story it introduces.
                blocks.append(("header", xs[col], y, section))
                y += HEADER_H
            blocks.append(
                ("story", xs[col], y, (hl_lines, body_lines))
            )
            y += h
    return blocks


def fit_layout(col_top):
    """Try progressively shorter bodies until everything fits."""
    for limit in (140, 120, 105, 95, 85, 78, 70, 60):
        blocks = flow_columns(limit, col_top)
        if blocks is not None:
            return blocks, limit
    raise RuntimeError("stories do not fit even with minimal bodies")


# --------------------------------------------------------------------------
# Page rendering.
# --------------------------------------------------------------------------

def render():
    canvas = Canvas(W, H, PAPER)
    canvas.rect(10, 10, W - 20, H - 20, INK, 2)
    canvas.rect(16, 16, W - 32, H - 32, INK, 1)

    # Masthead.
    canvas.draw_text_centered(W // 2, 28, MASTHEAD, 5, INK, bold=True)
    canvas.draw_text_centered(W // 2, 68, DATELINE, 1, INK)
    canvas.hline(CONTENT_X0, 84, CONTENT_X1 - CONTENT_X0, INK, 2)
    canvas.hline(CONTENT_X0, 88, CONTENT_X1 - CONTENT_X0, INK, 1)

    # Lead story box.
    lead_head, lead_body = LEAD
    box_x0, box_y0 = CONTENT_X0, 94
    box_x1 = CONTENT_X1
    lead_inner_w = box_x1 - box_x0 - 24
    lead_hl = wrap_text(lead_head, lead_inner_w, 3)
    lead_bl = wrap_text(lead_body, lead_inner_w, 2)
    box_h = 10 + 7 + 6 + len(lead_hl) * 22 + 6 + len(lead_bl) * 18 + 10
    canvas.rect(box_x0, box_y0, box_x1 - box_x0, box_h, INK, 2)
    y = box_y0 + 10
    canvas.draw_text(box_x0 + 12, y, "LEAD STORY", 1, RED, bold=True)
    y += 7 + 6
    for line in lead_hl:
        canvas.draw_text(box_x0 + 12, y, line, 3, INK, bold=True)
        y += 22
    y += 6
    for line in lead_bl:
        canvas.draw_text(box_x0 + 12, y, line, 2, INK)
        y += 18

    # "By the numbers" strip.
    bar_y0 = box_y0 + box_h + 6
    bar_h = 32
    canvas.fill_rect(CONTENT_X0, bar_y0, CONTENT_X1 - CONTENT_X0, bar_h, BAR)
    canvas.draw_text(
        CONTENT_X0 + 10, bar_y0 + 12, "BY THE NUMBERS", 1, GOLD, bold=True
    )
    mid1 = "  |  ".join(NUMBERS[:4])
    mid2 = "  |  ".join(NUMBERS[4:])
    canvas.draw_text_centered(W // 2, bar_y0 + 5, mid1, 1, PAPER)
    canvas.draw_text_centered(W // 2, bar_y0 + 17, mid2, 1, PAPER)

    # Story columns.
    col_top = bar_y0 + bar_h + 8
    blocks, limit = fit_layout(col_top)
    for kind, x, y, payload in blocks:
        if kind == "header":
            canvas.draw_text(x, y, payload, 1, RED, bold=True)
            canvas.hline(x, y + 9, column_width(), RED, 1)
        else:
            hl_lines, body_lines = payload
            yy = y
            for line in hl_lines:
                canvas.draw_text(x, yy, line, HEADLINE_SCALE, INK, bold=True)
                yy += HEADLINE_LEAD
            yy += 2
            for line in body_lines:
                canvas.draw_text(x, yy, line, BODY_SCALE, INK)
                yy += BODY_LEAD

    # Footer.
    canvas.draw_text_centered(W // 2, 1000, FOOTER, 1, GREY)
    return canvas, limit


def count_stories():
    total = 1  # the lead story
    for _section, stories in SECTIONS:
        total += len(stories)
    return total


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(
        os.getcwd(), "out"
    )
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    canvas, limit = render()
    data = encode_png(canvas)
    with open(out_path, "wb") as fh:
        fh.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%d bytes, sha256 %s)" % (out_path, len(data), digest))
    print("stories: %d (body limit %d chars)" % (count_stories(), limit))
    if len(data) > 1024 * 1024:
        print("ERROR: PNG exceeds 1 MiB", file=sys.stderr)
        sys.exit(1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
