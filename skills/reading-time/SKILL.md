---
name: reading-time
description: >-
  Estimate reading time of Markdown or text and write to a target length with
  research-based rates. Use for "a 5-minute read" or "how long to read this?",
  not word counts or talk times.
license: MIT
compatibility: >-
  Needs uv (it installs Python 3.10+ and the script's dependencies). Network
  access only on the first run, to download the dependencies; the estimate
  itself runs offline.
---

# Reading time

Turn a target reading time into a word budget, and measure how long a text
takes to read silently, for understanding, with the rates of the
Brysbaert (2019) meta-analysis: 238 words per minute (wpm) for English
nonfiction, not the often-quoted 250–300. Tables and code count separately,
at slower rates. The figure is approximate, like a blog's "5 min read":
readers differ a lot.

## When to use

- **Create:** a request to write or rewrite content readable in a given time
  ("a 5-minute read on X", "a one-pager I can read in 2 minutes", "a
  newsletter under 10 minutes").
- **Measure:** a request for how long a text or file takes to read.

Not for lengths in words, characters or pages (count those directly), nor
for speaking or presentation times ("a 5-minute talk"): reading aloud is a
different, slower task.

## The script

Run [scripts/reading_time.py](scripts/reading_time.py) with `uv` from this
skill's folder (paths are relative to it). The first run downloads its
dependencies; later runs are offline. The last line of the output is always
the result; `-v` adds a breakdown above it.

```sh
uv run scripts/reading_time.py budget -m 5 -l it    # 1425 words
uv run scripts/reading_time.py estimate draft.md    # 5 min
uv run scripts/reading_time.py estimate -v -l it -  # stdin, with breakdown
uv run scripts/reading_time.py --help
```

- `budget -m MINUTES`: the most words (characters for Chinese and Japanese)
  that still read in the target time.
- `estimate [FILE|-]`: minutes rounded up, at least 1. Markdown by default;
  `--plain` for plain text.
- `-l CODE`: the text's language as an ISO 639-1 code (`en`, `it`, `zh`,
  ...; a region like `en-US` is ignored). Default `en`.

Always pass `-l` for text not in English: you know the language you write.
Use one language per estimate; for mixed text pass the main language.

## Create content for a target time

1. Get the budget: `budget -m <minutes> -l <lang>`.
2. Write the draft to a file, aiming slightly under the budget. Tables and
   code blocks cost more time per word than prose, so a draft with them
   needs fewer words.
3. Measure it: `estimate -l <lang> <file>`.
4. If the result is above the target, cut; if it is clearly below (say,
   more than 20% under the budget), extend with substance, not padding.
   Measure again.
5. Stop when the rounded figure equals the target ("5 min" for a 5-minute
   read). Don't polish to hit an exact word count: the estimate isn't that
   precise.

Tell the user the final estimate, for example "about a 5-minute read
(1,150 words)".

## Measure a text

Run `estimate` on the file, or pipe the text to `estimate -`. Report the
figure as "about N min". Add the breakdown from `-v` when the text mixes
prose with tables or code, or when the user asks how it was computed.

## What it counts

- **Prose:** headings, paragraphs, lists, block quotes and inline code, at
  the language's rate.
- **Tables:** words in cells, at half the prose rate.
- **Code blocks:** identifiers, keywords and literals, at a third of the
  prose rate.
- **Not counted:** front matter, HTML (including comments), URLs (link text
  counts), images and Markdown syntax.

The table and code rates are heuristics, not research results. Rates, their
sources and the language list are in
[references/rates.md](references/rates.md).

## Languages

Rates for Arabic `ar`, Chinese `zh`, Dutch `nl`, English `en`, Finnish `fi`,
French `fr`, German `de`, Hebrew `he`, Italian `it`, Korean `ko`, Spanish
`es` and Swedish `sv`. Other codes use the English rate and print a note on
stderr: mention it to the user. Chinese and Japanese (`ja`) are counted in
characters, at 1.5 characters per word.

## Example

Request: "Write a 3-minute read about tide pools, in Italian."

```text
$ uv run scripts/reading_time.py budget -m 3 -l it
855 words
$ uv run scripts/reading_time.py estimate -l it tide-pools.md
4 min        # too long: cut a section, measure again
$ uv run scripts/reading_time.py estimate -l it tide-pools.md
3 min        # done
```
