#!/usr/bin/env python3
"""Sum up 3 December's world news in one image.

Renders a one-page editorial news poster (1024 x 1024 PNG) naming the day
-- Thursday 3 December 2026 -- and its six biggest stories, and writes it
to /output/entry.png (override the directory with the MAKEFUN_OUTPUT_DIR
environment variable, or pass a full output path as argv[1]).

Pure Python 3 standard library: the PNG is encoded by hand with zlib and
the type is a built-in 5x7 pixel font, so the program needs no installed
packages, no network, no clock and no randomness.  Two runs write exactly
the same bytes.
"""

import os
import struct
import sys
import zlib

# --------------------------------------------------------------------------
# 5x7 pixel font.  Each glyph is 7 rows of 5 pixels, '#' = ink.
# --------------------------------------------------------------------------

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "....#", "....#", "....#", "....#", "#...#", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": (".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".#...", "#...."),
    "'": (".##..", ".##..", "..#..", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".#...", "#...."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", ".##.."),
    "?": (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#.##", "#..##"),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "*": (".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "·": (".....", ".....", ".....", ".##..", ".##..", ".....", "....."),
}

ALIASES = {"’": "'", "‘": "'", "–": "-", "—": "-", "…": "...", "•": "·"}


def glyph(ch):
    ch = ALIASES.get(ch, ch)
    return FONT.get(ch.upper(), FONT[" "])


def text_width(text, scale):
    """Pixel width of a string: 5 px glyph + 1 px gap per character."""
    if not text:
        return 0
    return (len(text) * 6 - 1) * scale


def wrap(text, scale, max_width):
    """Greedy word wrap to lines that fit max_width at the given scale."""
    lines = []
    current = ""
    for word in text.split():
        trial = word if not current else current + " " + word
        if text_width(trial, scale) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# --------------------------------------------------------------------------
# Framebuffer and drawing primitives (RGB, 8-bit).
# --------------------------------------------------------------------------

W, H = 1024, 1024
PAPER = (247, 243, 234)
INK = (24, 22, 20)
GREY = (96, 90, 82)
RED = (178, 34, 30)
BLUE = (30, 64, 128)
PURPLE = (96, 44, 128)
GREEN = (24, 104, 60)
BROWN = (160, 82, 20)
TEAL = (10, 110, 116)
LIGHT_RULE = (205, 198, 184)


class Canvas:
    def __init__(self, width, height, colour):
        self.w = width
        self.h = height
        self.px = bytearray(colour) * (width * height)

    def rect(self, x, y, w, h, colour):
        if w <= 0 or h <= 0:
            return
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def text(self, x, y, text, scale, colour, bold=False):
        """Draw text with its top-left at (x, y); returns the height used."""
        cx = x
        for ch in text:
            rows = glyph(ch)
            for ry, row in enumerate(rows):
                for rx, cell in enumerate(row):
                    if cell == "#":
                        self.rect(cx + rx * scale, y + ry * scale,
                                  scale + (1 if bold else 0), scale, colour)
            cx += 6 * scale
        return 7 * scale

    def text_block(self, x, y, text, scale, colour, max_width,
                   line_gap=6, bold=False):
        """Draw wrapped text; returns the y just below the block."""
        lines = wrap(text, scale, max_width)
        lh = 7 * scale + line_gap
        for i, line in enumerate(lines):
            self.text(x, y + i * lh, line, scale, colour, bold=bold)
        return y + len(lines) * lh - line_gap


# --------------------------------------------------------------------------
# The day's news: events of Thursday 3 December 2026 (hardcoded, verified
# against Reuters / AP / SCMP / UN WMO reporting of that day).
# --------------------------------------------------------------------------

STORIES = [
    {
        "tag": "MIDDLE EAST · ENERGY",
        "colour": RED,
        "headline": "TANKER HITS SEA MINE IN STRAIT OF HORMUZ",
        "sub": "Iran's Revolutionary Guard says an oil tanker exploded and "
               "caught fire leaving the strait by an unauthorised route, "
               "under US air cover.",
    },
    {
        "tag": "UKRAINE WAR",
        "colour": BLUE,
        "headline": "RUSSIAN STRIKES KILL AT LEAST 24 ACROSS UKRAINE",
        "sub": "A missile hit a Kyiv shopping centre, killing four. "
               "Germany's embassy was damaged, and Berlin summoned "
               "Russia's ambassador in protest.",
    },
    {
        "tag": "TECH · WASHINGTON",
        "colour": PURPLE,
        "headline": "NVIDIA CHIEF GRILLED BY SENATORS OVER CHINA",
        "sub": "Jensen Huang faced the Senate Banking Committee on chip "
               "smuggling and security risks, as his own general counsel's "
               "testimony contradicted him.",
    },
    {
        "tag": "CLIMATE",
        "colour": GREEN,
        "headline": "STRONGEST EL NINO ON RECORD TO LAST INTO 2027",
        "sub": "The UN weather agency sees a near-100% chance the powerful "
               "El Nino persists through March 2027, raising the risk of "
               "extreme heat, floods and drought.",
    },
    {
        "tag": "NEPAL · DISASTER",
        "colour": BROWN,
        "headline": "NEPAL DECLARES 3,915 FLOOD MISSING DEAD",
        "sub": "Four months after the August floods, Kathmandu declared "
               "the missing legally dead: 3,292 Nepalis and 623 foreigners "
               "from 19 countries, clearing families to claim benefits.",
    },
    {
        "tag": "ISRAEL · POLITICS",
        "colour": TEAL,
        "headline": "EISENKOT NEARS DEAL TO UNSEAT NETANYAHU",
        "sub": "The prime minister-elect moved back on track to form a "
               "coalition after allied lawmakers defied their own leader's "
               "rejection of an Arab-backed arrangement.",
    },
]


# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------

MARGIN = 56
CONTENT_W = W - 2 * MARGIN
COL_GAP = 36
COL_W = (CONTENT_W - COL_GAP) // 2


def draw_story(cv, x, y, story):
    cv.rect(x, y + 2, 10, 10, story["colour"])
    cv.text(x + 18, y, story["tag"], 2, story["colour"], bold=True)
    y += 24
    y = cv.text_block(x, y, story["headline"], 3, INK, COL_W,
                      line_gap=8, bold=True)
    y += 6
    y = cv.text_block(x, y, story["sub"], 2, (52, 48, 44), COL_W,
                      line_gap=7)
    return y


def render():
    cv = Canvas(W, H, PAPER)

    # Masthead
    y = 40
    cv.text(MARGIN, y, "WORLD NEWS · ONE DAY · ONE PAGE", 3, GREY, bold=True)
    cv.text(W - MARGIN - text_width("EST. 2026", 3), y, "EST. 2026", 3, GREY)
    y += 30
    cv.rect(MARGIN, y, CONTENT_W, 5, INK)
    y += 16
    cv.text(MARGIN, y, "THURSDAY", 12, INK, bold=True)
    y += 7 * 12 + 8
    cv.text(MARGIN, y, "3 DECEMBER 2026", 10, RED, bold=True)
    y += 7 * 10 + 12
    cv.rect(MARGIN, y, CONTENT_W, 8, RED)
    y += 24

    # Vertical divider between the two story columns
    cv.rect(MARGIN + COL_W + COL_GAP // 2 - 1, y, 2, 600, LIGHT_RULE)

    # Stories in two independent columns
    left_x = MARGIN
    right_x = MARGIN + COL_W + COL_GAP
    ys = [y, y]
    for i, story in enumerate(STORIES):
        col = i % 2
        x = left_x if col == 0 else right_x
        end = draw_story(cv, x, ys[col], story)
        ys[col] = end + 12
        cv.rect(x, ys[col], COL_W, 2, LIGHT_RULE)
        ys[col] += 16

    # Footer
    fy = max(ys) + 6
    cv.rect(MARGIN, fy, CONTENT_W, 4, INK)
    fy += 16
    cv.text(MARGIN, fy, "SIX STORIES · ONE DAY · EVERY TIME ZONE", 2, GREY,
            bold=True)
    fy += 24
    cv.text(MARGIN, fy,
            "SOURCES: REUTERS · AP · SCMP · UN WMO — REPORTED 3 DEC 2026",
            2, GREY)
    return cv


# --------------------------------------------------------------------------
# PNG encoding (deterministic: fixed filter, fixed zlib settings)
# --------------------------------------------------------------------------

def encode_png(cv):
    raw = bytearray()
    stride = cv.w * 3
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * stride:(yy + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def output_path():
    if len(sys.argv) > 1:
        return sys.argv[1]
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return os.path.join(out_dir, "entry.png")


def main():
    data = encode_png(render())
    path = output_path()
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
