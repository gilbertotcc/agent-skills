# reading-time

An agent skill to estimate how long a text takes to read, and to write
content for a target reading time ("a 5-minute read on X"). It turns the
target into a word budget, then measures the draft until the estimate
matches, using reading rates from research rather than guesses. It handles
Markdown or plain text in 12 languages, counting prose, tables and code
separately. Reading aloud, presentation timing, skimming and mixed-language
texts are out of scope.

## Install

```sh
npx skills add gilbertotcc/agent-skills --skill reading-time
```

## Requirements

- **[uv](https://docs.astral.sh/uv/)** (required, runs the estimator
  script): it installs Python 3.10 or later and the script's dependencies
  on first use. See the [uv installation guide][uv-install].
- Network access: only on the first run, for `uv` to download Python if
  needed and the dependencies below from PyPI. Later runs work offline.

The script's dependencies, including transitive ones, all allow commercial
use without copyleft obligations:

| Package           | License                    | Used for                        |
| ----------------- | -------------------------- | ------------------------------- |
| [markdown-it-py]  | MIT                        | Markdown parsing                |
| [mdit-py-plugins] | MIT                        | Front matter detection          |
| [mdurl]           | MIT                        | URL handling, by markdown-it-py |
| [regex]           | Apache-2.0 AND CNRI-Python | Unicode-aware word segmentation |

## Security & Privacy

- Data leaving the machine: none from the skill. On first use, `uv`
  downloads Python and the packages above from their public indexes; your
  text is never sent anywhere.
- Credentials: none.
- Local side effects: the agent runs the script with `uv run`, which reads
  the files or text it is given and writes nothing; `uv` caches Python and
  the packages in its own cache folder. The agent writes or edits your
  content only when you ask it to create or rewrite it.

## How it works

Most tools assume 250–300 words per minute. A meta-analysis of 190 studies
([Brysbaert, 2019]) measured 238 wpm for adults reading English nonfiction
silently, for understanding, and different rates in other languages, mainly
because languages need different numbers of words to say the same thing.
The skill uses those rates:

- To **write** for a target time, the agent asks the script for a word
  budget, drafts, measures the draft and trims or extends it until the
  rounded estimate equals the target.
- To **measure**, the script parses the Markdown, counts words in prose,
  table cells and code blocks separately, and divides each by its rate.
  Tables and code are read more slowly: the script uses half and a third of
  the prose rate, heuristics that no study measures. Front matter, URLs,
  HTML and Markdown syntax don't count. Chinese and Japanese are counted in
  characters, at 1.5 characters per word as in the paper.

The result is approximate, rounded up to whole minutes: real readers vary
widely (most adults read 175–300 wpm). The rates, their sources and the
heuristics are listed in [references/rates.md](references/rates.md).

Tools:

- [uv](https://docs.astral.sh/uv/) runs the single-file script with its
  dependencies declared inline, so no install step or virtual environment
  is needed.
- [markdown-it-py] parses Markdown the CommonMark way, with tables, so the
  script counts structure rather than guessing it from raw text.
- [regex] finds words by Unicode letter and number classes, in any script.

## References

- [Brysbaert, 2019]: the meta-analysis behind the rates.
- [Reading speed statistics][speakwise]: a plain-language summary of the
  same figures, with screen versus paper and age data.

[Brysbaert, 2019]: https://doi.org/10.1016/j.jml.2019.104047
[markdown-it-py]: https://github.com/executablebooks/markdown-it-py
[mdit-py-plugins]: https://github.com/executablebooks/mdit-py-plugins
[mdurl]: https://github.com/executablebooks/mdurl
[regex]: https://github.com/mrabarnett/mrab-regex
[speakwise]: https://speakwiseapp.com/blog/reading-speed-statistics
[uv-install]: https://docs.astral.sh/uv/getting-started/installation/
