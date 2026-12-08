#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "markdown-it-py>=3",
#   "mdit-py-plugins>=0.4",
#   "regex>=2024.4.16",
# ]
# ///
"""Estimate silent reading time of text, or turn a time into a word budget."""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass

import regex
from markdown_it import MarkdownIt
from mdit_py_plugins.front_matter import front_matter_plugin

# --- Constants -------------------------------------------------------------

# Silent reading rates for understanding, words per minute. Source: Brysbaert,
# M. (2019), "How many words do we read per minute?", Journal of Memory and
# Language, 109, Table 5. English is the nonfiction mean from the
# meta-analysis (Table 5 lists 236).
RATES = {
    "ar": 181, "zh": 260, "nl": 228, "en": 238, "fi": 195, "fr": 214,
    "de": 260, "he": 224, "it": 285, "ko": 226, "es": 278, "sv": 218,
}  # fmt: skip
FALLBACK = "en"

# Languages written without spaces: counted in characters. Brysbaert converts
# Chinese characters to words at 1.5 characters per word; applied to Japanese
# as an approximation (it has no rate of its own and uses the English one).
NO_SPACE_LANGS = {"zh", "ja"}
CHARS_PER_WORD = 1.5

# HEURISTICS, not research results. Tables are scanned across rows and columns
# rather than read linearly; code is read non-linearly, slower token by token.
# Neither source measures them. Factors multiply the prose rate.
TABLE_FACTOR = 0.5
CODE_FACTOR = 1 / 3

WORD = regex.compile(r"[\p{L}\p{M}\p{N}]+(?:['’\-][\p{L}\p{M}\p{N}]+)*")
CJK = regex.compile(r"[\p{Han}\p{Hiragana}\p{Katakana}]")
TOKEN = regex.compile(r"[\p{L}\p{N}_]+")
LANG_RE = regex.compile(r"^[a-z]{2,3}$")
# Bare URLs (scheme:// or www.) in text: not counted, like link targets.
URL = regex.compile(r"(?:\b[\p{L}][\p{L}\p{N}+.\-]*://|\bwww\.)\S+")
BR = regex.compile(r"^<br\s*/?>$", regex.IGNORECASE)


class UsageError(Exception):
    pass


class RuntimeFailure(Exception):
    pass


@dataclass
class Counts:
    prose: float = 0  # words
    table: float = 0  # words
    code: int = 0  # tokens
    prose_chars: int = 0  # CJK characters included in prose
    table_chars: int = 0


# --- Counting --------------------------------------------------------------


def words_in(text: str, cjk: bool) -> tuple[float, int]:
    """Return (words, CJK characters) for a piece of text, minus bare URLs."""
    text = URL.sub(" ", text)
    if not cjk:
        return len(WORD.findall(text)), 0
    chars = len(CJK.findall(text))
    return chars / CHARS_PER_WORD + len(WORD.findall(CJK.sub(" ", text))), chars


def count(text: str, lang: str, plain: bool) -> Counts:
    cjk = lang in NO_SPACE_LANGS
    c = Counts()
    if plain:
        c.prose, c.prose_chars = words_in(text, cjk)
        return c
    md = MarkdownIt("commonmark").enable("table").use(front_matter_plugin)
    in_table = False
    for tok in md.parse(text):
        if tok.type == "table_open":
            in_table = True
        elif tok.type == "table_close":
            in_table = False
        elif tok.type in ("fence", "code_block"):
            c.code += len(TOKEN.findall(tok.content))
        elif tok.type == "inline":
            w, ch = words_in(inline_text(tok.children or []), cjk)
            if in_table:
                c.table += w
                c.table_chars += ch
            else:
                c.prose += w
                c.prose_chars += ch
    return c


def inline_text(children: list) -> str:
    """Join countable inline text; skip images, raw HTML and autolinks."""
    parts: list[str] = []
    in_autolink = False
    for t in children:
        if t.type == "link_open" and t.markup == "autolink":
            in_autolink = True
        elif t.type == "link_close":
            in_autolink = False
        elif t.type in ("softbreak", "hardbreak") or (
            t.type == "html_inline" and BR.match(t.content)
        ):
            parts.append(" ")
        elif t.type in ("text", "code_inline") and not in_autolink:
            parts.append(t.content)
        # image, other html_inline and everything else: skipped
    return "".join(parts)


# --- Commands --------------------------------------------------------------


def rate_for(lang: str) -> int:
    return RATES.get(lang, RATES[FALLBACK])


def estimate(text: str, lang: str, plain: bool, verbose: bool) -> str:
    c = count(text, lang, plain)
    r = rate_for(lang)
    parts = [
        ("prose", c.prose, c.prose_chars, "words", r),
        ("tables", c.table, c.table_chars, "words", r * TABLE_FACTOR),
        ("code", c.code, 0, "tokens", r * CODE_FACTOR),
    ]
    lines = [f"language: {lang} ({r} wpm)"]
    total = 0.0
    for name, n, chars, unit, rate in parts:
        minutes = n / rate
        total += minutes
        shown = f"{n:g}" if unit == "tokens" else f"{round(n)}"
        extra = f" ({chars} characters)" if chars else ""
        lines.append(
            f"{name}: {shown} {unit}{extra} @ {rate:.0f} wpm = {minutes:.2f} min"
        )
    lines.append(f"total: {total:.2f} min")
    lines.append(f"{max(1, math.ceil(round(total, 9)))} min")
    return "\n".join(lines if verbose else lines[-1:])


def budget(minutes: float, lang: str, verbose: bool) -> str:
    r = rate_for(lang)
    unit, mult = ("characters", CHARS_PER_WORD) if lang in NO_SPACE_LANGS else ("words", 1)
    whole = math.ceil(minutes)
    lower = 1 if whole == 1 else math.floor((whole - 1) * r * mult) + 1
    upper = math.floor(whole * r * mult)
    lines = [
        f"language: {lang} ({r} wpm)",
        f"range: {lower}–{upper} {unit} round to {whole} min",
        f"{math.floor(minutes * r * mult)} {unit}",
    ]
    return "\n".join(lines if verbose else lines[-1:])


# --- CLI -------------------------------------------------------------------

DESCRIPTION = """\
Estimate silent reading time (reading for understanding) from Brysbaert
(2019) rates, or turn a target time into a word budget.

Examples:
  uv run reading_time.py estimate draft.md            # 5 min
  uv run reading_time.py estimate -v -l it nota.md    # with breakdown
  cat post.md | uv run reading_time.py estimate
  uv run reading_time.py budget -m 5 -l es            # 1390 words
"""

OPTIONS = """\
Options:
  -l, --lang CODE    ISO 639-1 code (en, it, zh, ...; region ignored);
                     default en; unknown codes fall back to English
  -m, --minutes N    Target reading time (budget), positive number
      --plain        Treat input as plain text, not Markdown
  -v, --verbose      Show prose/table/code counts, rates and times
  -h, --help         Show this help

"""

EPILOG = """\
Exit status: 0 ok, 1 error (unreadable file, bad encoding),
2 usage error (bad option, value or language format).
"""

LANG_HELP = """\
ISO 639-1 code (en, it, zh, ...; region ignored);
default en; unknown codes fall back to English"""


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        sys.stderr.write(f"error: {message}\nTry '{self.prog} --help'.\n")
        sys.exit(2)


class TopParser(Parser):
    def format_help(self) -> str:
        return (f"Usage: {self.usage}\n\n"
                f"{DESCRIPTION}\n{OPTIONS}{EPILOG}")


def positive(value: str) -> float:
    try:
        n = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid number: '{value}'") from None
    if not math.isfinite(n) or n <= 0:
        raise argparse.ArgumentTypeError(f"must be a positive number: '{value}'")
    return n


def build_parser() -> Parser:
    fmt = argparse.RawDescriptionHelpFormatter
    p = TopParser(
        prog="reading_time.py",
        usage=(
            "reading_time.py estimate [-l LANG] [--plain] [-v] [FILE|-]\n"
            "       reading_time.py budget -m MINUTES [-l LANG] [-v]"
        ),
        description=DESCRIPTION,
        epilog=EPILOG,
        formatter_class=fmt,
    )
    sub = p.add_subparsers(dest="cmd", metavar="COMMAND", parser_class=Parser)
    sub.required = True
    e = sub.add_parser("estimate", help="estimate reading time", formatter_class=fmt,
                       usage="reading_time.py estimate [-l LANG] [--plain] [-v] [FILE|-]",
                       prog="reading_time.py estimate")
    e.add_argument("file", nargs="?", metavar="FILE", help="input file, or - for stdin")
    e.add_argument("--plain", action="store_true", help="treat input as plain text, not Markdown")
    b = sub.add_parser("budget", help="turn minutes into a word budget", formatter_class=fmt,
                       usage="reading_time.py budget -m MINUTES [-l LANG] [-v]",
                       prog="reading_time.py budget")
    b.add_argument("-m", "--minutes", required=True, type=positive, metavar="N",
                   help="target reading time, positive number")
    for sp in (e, b):
        sp.add_argument("-l", "--lang", default="en", metavar="CODE", help=LANG_HELP)
        sp.add_argument("-v", "--verbose", action="store_true",
                        help="show counts, rates and times" if sp is e else "show language and range")
    p.subs = sub.choices  # type: ignore[attr-defined]
    return p


def parse_lang(raw: str) -> str:
    code = regex.split(r"[-_]", raw.lower(), maxsplit=1)[0]
    if not LANG_RE.match(code):
        raise UsageError(f"invalid language code: '{raw}'")
    if code not in RATES:
        print(f"note: no rate for '{code}'; using English ({RATES[FALLBACK]} wpm)",
              file=sys.stderr)
    return code


def read_input(path: str | None) -> str:
    try:
        if path == "-" or (path is None and not sys.stdin.isatty()):
            return sys.stdin.buffer.read().decode("utf-8")
        if path is None:
            raise UsageError("no input: give FILE or pipe text on stdin")
        with open(path, encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        raise RuntimeFailure(f"{path or '-'}: not valid UTF-8") from None
    except OSError as exc:
        raise RuntimeFailure(f"{path}: {exc.strerror}") from None


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args, extra = parser.parse_known_args(argv)
    if extra:
        parser.subs[args.cmd].error(f"unrecognized arguments: {' '.join(extra)}")
    try:
        lang = parse_lang(args.lang)
        if args.cmd == "estimate":
            out = estimate(read_input(args.file), lang, args.plain, args.verbose)
        else:
            out = budget(args.minutes, lang, args.verbose)
    except UsageError as exc:
        sys.stderr.write(f"error: {exc}\nTry 'reading_time.py {args.cmd} --help'.\n")
        return 2
    except RuntimeFailure as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
