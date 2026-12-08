# Reading rates

The rates the script uses, where they come from, and which ones are
heuristics. They live as named constants at the top of
[../scripts/reading_time.py](../scripts/reading_time.py).

## Prose

All prose rates are silent reading for understanding by adults, from the
meta-analysis of 190 studies and 18,573 readers in ([Brysbaert, 2019]).

- **English: 238 wpm**, the meta-analysis mean for nonfiction. Table 5 of
  the paper lists 236 wpm for English over a different subset of studies;
  the script uses 238, the paper's headline figure. Fiction reads faster
  (260 wpm), but texts written with this skill are mostly nonfiction. Most
  adults read nonfiction at 175–300 wpm.
- **Other languages:** silent rates from Table 5. Languages differ in wpm
  mainly because they need different numbers of words to say the same
  thing, not because their readers are faster.

| Code | Language | wpm |
| ---- | -------- | --- |
| `ar` | Arabic   | 181 |
| `zh` | Chinese  | 260 |
| `nl` | Dutch    | 228 |
| `en` | English  | 238 |
| `fi` | Finnish  | 195 |
| `fr` | French   | 214 |
| `de` | German   | 260 |
| `he` | Hebrew   | 224 |
| `it` | Italian  | 285 |
| `ko` | Korean   | 226 |
| `es` | Spanish  | 278 |
| `sv` | Swedish  | 218 |

Any other language uses the English rate, and the script prints a note on
stderr.

## Languages without spaces

Chinese is written without spaces between words. The paper converts
characters to words at about 1.5 characters per word, and the script does
the same: Han, Hiragana and Katakana characters count individually, then
divide by 1.5. Japanese is counted the same way, as an approximation; it
has no Table 5 rate, so it uses the English rate with a note. Words in
other scripts inside such text (for example English names) count as words.

## Tables and code (heuristics)

Neither source measures how fast people read tables or code. These factors
are heuristics, not research results:

- **Tables: half the prose rate.** Readers scan across rows and columns,
  match cells to headers and compare values, rather than read in one pass.
  Only the words in cells count, not pipes or alignment rows.
- **Code blocks: a third of the prose rate** (about 80 tokens per minute in
  English). Code is read non-linearly, symbol by symbol, tracing names and
  control flow. Identifiers, keywords and literals count; punctuation and
  operators don't.

Inline code counts as prose.

## Not counted

Front matter, HTML blocks and inline HTML (including comments; a `<br>`
still separates words), link and image URLs, bare URLs in text, image alt
text, autolinks and Markdown syntax. Images, figures
and embedded media add no time.

## Not modeled

- **Word length.** For English, the paper proposes `238 × 4.6 / mean word
  length` to adjust for text difficulty: texts with longer words read
  slower in wpm. The script uses flat rates instead; the formula is
  English-specific.
- **Readers.** Second-language readers are about 10–17% slower; older
  readers and children are slower too. There are no reader profiles.
- **Skimming and scanning.** Faster "rates" lose comprehension, so the
  estimate assumes reading for understanding.
- **Reading aloud.** About 183 wpm in English: a different task, out of
  scope.

A secondary summary of these figures, with data on screen versus paper and
age, is ([Speakwise, n.d.]).

## References

Brysbaert, M. (2019). How many words do we read per minute? A review and
meta-analysis of reading rate. *Journal of Memory and Language*, *109*,
Article 104047. <https://doi.org/10.1016/j.jml.2019.104047>

Speakwise. (n.d.). *Reading speed statistics*.
<https://speakwiseapp.com/blog/reading-speed-statistics>

[Brysbaert, 2019]: https://doi.org/10.1016/j.jml.2019.104047
[Speakwise, n.d.]: https://speakwiseapp.com/blog/reading-speed-statistics
