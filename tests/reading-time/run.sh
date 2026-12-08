#!/usr/bin/env bash
# Offline tests for skills/reading-time/scripts/reading_time.py.
# Lives outside the skill so it does not ship with it. Needs uv (the script's
# dependencies are installed on first run). Run: bash run.sh
set -uo pipefail

here=$(cd "$(dirname "$0")" && pwd)
script=$here/../../skills/reading-time/scripts/reading_time.py
fx=$here/fixtures

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

pass=0
fail=0
out="" err="" rc=0

run() { # run ARGS... ; sets out, err, rc (stdin closed)
  rc=0
  out=$(uv run --quiet --script "$script" "$@" 2>"$tmp/err" </dev/null) || rc=$?
  err=$(cat "$tmp/err")
}

runin() { # runin FILE ARGS... ; same, with FILE on stdin
  local f=$1
  shift
  rc=0
  out=$(uv run --quiet --script "$script" "$@" 2>"$tmp/err" <"$f") || rc=$?
  err=$(cat "$tmp/err")
}

t() { # t NAME CONDITION (evaluated after run)
  if eval "$2"; then
    echo "PASS: $1"; pass=$((pass + 1))
  else
    echo "FAIL: $1 (rc=$rc out=[$out] err=[$err])"; fail=$((fail + 1))
  fi
}

has() { [[ $1 == *"$2"* ]]; }
last() { tail -n 1 <<<"$1"; }
total() { sed -n 's/^total: \([0-9.]*\) min$/\1/p' <<<"$out"; }
gt() { awk -v a="$1" -v b="$2" 'BEGIN { exit !(a > b) }'; }

words() { # words N -> N English words, 10 per line
  awk -v n="$1" 'BEGIN { for (i = 1; i <= n; i++) printf "word%s", (i % 10 ? " " : "\n"); print "" }'
}
chars() { # chars N -> N Han characters on one line
  awk -v n="$1" 'BEGIN { for (i = 1; i <= n; i++) printf "字"; print "" }'
}

hint="Try 'reading_time.py --help'."

run --help
t "--help exits 0 on stdout" '[[ $rc -eq 0 && -z $err ]] && has "$out" "Usage: reading_time.py" && has "$out" "Exit status"'
run estimate --help
t "estimate --help exits 0" '[[ $rc -eq 0 && -z $err ]] && has "$out" "--plain"'
run budget --help
t "budget --help exits 0" '[[ $rc -eq 0 && -z $err ]] && has "$out" "--minutes"'

run
t "no subcommand is usage error" '[[ $rc -eq 2 && -z $out ]] && has "$err" "error:" && has "$err" "$hint"'
run --bogus
t "unknown option is usage error" '[[ $rc -eq 2 ]] && has "$err" "$hint"'
run estimate --bogus
t "subcommand option error hints at subcommand help" '[[ $rc -eq 2 ]] && has "$err" "Try '"'"'reading_time.py estimate --help'"'"'."'
run budget
t "budget without -m is usage error" '[[ $rc -eq 2 ]] && has "$err" "error:"'
for m in 0 -1 abc nan; do
  run budget -m "$m"
  t "budget -m $m is usage error" '[[ $rc -eq 2 && -z $out ]] && has "$err" "error:"'
done
run budget -m 1 --lang 'e n'
t "--lang with space is usage error" '[[ $rc -eq 2 ]] && has "$err" "invalid language code"'
run budget -m 1 --lang 1
t "--lang 1 is usage error" '[[ $rc -eq 2 ]]'
run estimate "$tmp/missing.md"
t "missing file exits 1" '[[ $rc -eq 1 ]] && has "$err" "missing.md" && ! has "$err" "Traceback"'
run estimate "$fx/invalid-utf8.txt"
t "invalid UTF-8 exits 1" '[[ $rc -eq 1 ]] && has "$err" "UTF-8" && ! has "$err" "Traceback"'

words 2380 >"$tmp/w2380.md"
words 2381 >"$tmp/w2381.md"
run estimate "$tmp/w2380.md"
t "2380 words is 10 min" '[[ $rc -eq 0 && $out == "10 min" && -z $err ]]'
run estimate "$tmp/w2381.md"
t "2381 words is 11 min" '[[ $out == "11 min" ]]'
printf 'just three words\n' >"$tmp/three.md"
run estimate "$tmp/three.md"
t "3 words is 1 min" '[[ $out == "1 min" ]]'
: >"$tmp/empty.md"
run estimate "$tmp/empty.md"
t "empty input is 1 min" '[[ $rc -eq 0 && $out == "1 min" ]]'

run estimate -v "$tmp/w2380.md"
t "verbose: prose line and total" 'has "$out" "prose: 2380 words @ 238 wpm = 10.00 min" && has "$out" "language: en (238 wpm)" && [[ $(total) == 10.00 ]]'
t "verbose last line equals plain output" '[[ $(last "$out") == "10 min" ]]'

# Same words as prose, table and code
words 120 >"$tmp/p.md"
{ echo "| a | b |"; echo "|---|---|"; awk 'BEGIN { for (i = 0; i < 60; i++) print "| w" i " | x" i " |" }'; } >"$tmp/t.md"
{ echo '```'; words 120; echo '```'; } >"$tmp/c.md"
run estimate -v "$tmp/p.md"; prose_total=$(total)
run estimate -v "$tmp/t.md"; table_total=$(total)
t "table: counts 122 words, none as prose" 'has "$out" "tables: 122 words" && has "$out" "prose: 0 words"'
run estimate -v "$tmp/c.md"; code_total=$(total)
t "code: counts 120 tokens (digits included)" 'has "$out" "code: 120 tokens" && has "$out" "prose: 0 words"'
t "table takes longer than prose" 'gt "$table_total" "$prose_total"'
t "code takes longer than prose" 'gt "$code_total" "$table_total"'

# Markdown syntax is not counted (fixture: 18 prose words, 5 table words, 8 code tokens)
run estimate -v "$fx/syntax.markdown"
t "syntax fixture: exact prose count" 'has "$out" "prose: 18 words"'
t "syntax fixture: exact table count" 'has "$out" "tables: 5 words"'
t "syntax fixture: fenced + indented code tokens" 'has "$out" "code: 8 tokens"'
printf 'text `inline code` text\n' >"$tmp/inline.md"
run estimate -v "$tmp/inline.md"
t "inline code counts as prose" 'has "$out" "prose: 4 words" && has "$out" "code: 0 tokens"'
printf 'text\n\n    indented one\n    indented two\n' >"$tmp/indent.md"
run estimate -v "$tmp/indent.md"
t "indented block counts as code" 'has "$out" "prose: 1 words" && has "$out" "code: 4 tokens"'
printf 'one two three https://example.com/a/b/c and www.example.org/x/y four\n' >"$tmp/bare.md"
run estimate -v "$tmp/bare.md"
t "bare URLs are not counted" 'has "$out" "prose: 5 words"'
run estimate -v --plain "$tmp/bare.md"
t "bare URLs are not counted in --plain" 'has "$out" "prose: 5 words"'
printf 'one<br>two<br/>three <b>four</b>five\n' >"$tmp/br.md"
run estimate -v "$tmp/br.md"
t "<br> separates words; other inline tags don't" 'has "$out" "prose: 4 words"'

# Budgets
run budget -m 10
t "budget 10 min = 2380 words" '[[ $rc -eq 0 && $out == "2380 words" ]]'
run budget -m 1 -l it
t "budget 1 min it = 285 words" '[[ $out == "285 words" ]]'
run budget -m 2 -l zh
t "budget 2 min zh = 780 characters" '[[ $out == "780 characters" ]]'
run budget -m 5 -l es
t "budget 5 min es = 1390 words" '[[ $out == "1390 words" ]]'
run budget -m 10 -v
t "budget -v: range then budget last" '[[ $(last "$out") == "2380 words" ]] && has "$out" "range: 2143–2380 words round to 10 min"'
run budget -m 0.5 -v
t "budget under a minute: range starts at 1" 'has "$out" "range: 1–238 words round to 1 min" && [[ $(last "$out") == "119 words" ]]'
for pair in ar:181 zh:260 nl:228 en:238 fi:195 fr:214 de:260 he:224 it:285 ko:226 es:278 sv:218; do
  code=${pair%%:*} rate=${pair##*:}
  unit=words
  [[ $code == zh ]] && { unit=characters; rate=$((rate * 3 / 2)); }
  run budget -m 1 -l "$code"
  t "budget 1 min $code = $rate $unit" '[[ $out == "$rate $unit" && -z $err ]]'
done

# Chinese and Japanese
chars 390 >"$tmp/zh390.md"
chars 391 >"$tmp/zh391.md"
run estimate -l zh "$tmp/zh390.md"
t "390 Han chars is 1 min" '[[ $out == "1 min" ]]'
run estimate -v -l zh "$tmp/zh390.md"
t "zh verbose: 260 words (390 characters)" 'has "$out" "prose: 260 words (390 characters) @ 260 wpm"'
run estimate -l zh "$tmp/zh391.md"
t "391 Han chars is 2 min" '[[ $out == "2 min" ]]'
printf '字字字 hello world 字字字\n' >"$tmp/mixed.md"
run estimate -v -l zh "$tmp/mixed.md"
t "zh mixed: Latin words added" 'has "$out" "prose: 6 words (6 characters)"'
run estimate -v -l ja "$tmp/zh390.md"
t "ja: note, English rate, characters counted" '[[ $rc -eq 0 ]] && has "$err" "note: no rate for '"'"'ja'"'"'; using English (238 wpm)" && has "$out" "(390 characters) @ 238 wpm"'

# Languages
run estimate -l pt "$tmp/three.md"
t "unknown language: note and English" '[[ $out == "1 min" ]] && [[ $err == "note: no rate for '"'"'pt'"'"'; using English (238 wpm)" ]]'
run budget -m 1 -l pt_BR
t "pt_BR strips region, falls back" '[[ $out == "238 words" ]] && has "$err" "no rate for '"'"'pt'"'"'"'
run budget -m 1 -l en-US
t "en-US works without note" '[[ $out == "238 words" && -z $err ]]'
run budget -m 1 -l IT
t "IT is case-insensitive" '[[ $out == "285 words" && -z $err ]]'

# Plain
printf '| a | b |\n|---|---|\n| c | d |\n' >"$tmp/pipes.md"
run estimate -v --plain "$tmp/pipes.md"
t "--plain counts a pipe table as prose" 'has "$out" "prose: 4 words" && has "$out" "tables: 0 words"'
run estimate -v "$tmp/pipes.md"
t "without --plain the table is a table" 'has "$out" "tables: 4 words"'

# stdin
runin "$tmp/w2380.md" estimate
t "stdin via pipe/redirect" '[[ $rc -eq 0 && $out == "10 min" ]]'
runin "$tmp/w2381.md" estimate -
t "stdin via -" '[[ $out == "11 min" ]]'

echo
echo "Passed: $pass, failed: $fail"
[[ $fail -eq 0 ]]
