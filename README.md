# منضّف كشف الحساب / Statement cleaner

Project 6 of 100. The idea: **errors**.

Live page: https://hamza44ahmed55.github.io/06-bank-csv-cleaner/ (the same cleaner in the
browser, in Arabic and English, for a phone).

A bank exports a month of transactions and every script that touches the file dies on row 147:
an amount written `1.250,50`, a date `03/04/2026`, a row with two cells where there should be
four. The usual fix is to open it by hand, delete the offending rows and lose track of what was
deleted. The alternative is worse: wrap the whole read in one `try` and skip whatever throws,
which turns a file with nine bad rows into a total that is quietly wrong.

**One idea: a row that cannot be read is not an error to hide and not a reason to stop; it is a
result with a line number and a reason, printed beside the rows that were read.** It would be used
for real by anyone reconciling a household account in Aswan against a bank export, and by a small
shop's bookkeeper who has to explain to an accountant why the statement and the books differ.

Every file in this repo is synthetic: made-up names, made-up amounts, a made-up account number.
No real statement appears anywhere, and none is needed.

## Where a real statement goes

Nowhere but your own machine. The command line reads the file you point it at, writes two files
next to it, and makes no network call at all: there is no HTTP client in the package. The page in
`docs/` reads the file inside the browser with `FileReader` and has no `fetch`, no `XMLHttpRequest`
and no analytics; closing the tab discards it. Nothing is uploaded, logged or sent to a third
party, and nothing is cached anywhere.

## The rules it applies

| Question | Rule used here |
| --- | --- |
| An unreadable row | kept out with its line number, the reason, and the cells exactly as they came, and written to a `.problems.csv` beside the clean file |
| A row with the wrong number of cells | kept out, too few or too many: a row that gained a column has shifted and cannot be trusted |
| A description or an unreadable cell starting with `=`, `+`, `-` or `@` | written as text in both CSV files, spaces or a tab in front included, so opening the export cannot run it; amounts stay numbers |
| A readable row with an unreadable balance | kept, because the payment belongs in the total, and reported as a warning naming its line |
| Exit code | 0 when every row was read, 1 when the file was cleaned but rows were kept out, 2 when nothing could be done |
| An ambiguous date | `03/04/2026` is refused with both readings named, unless `--dayfirst` or `--monthfirst` says which convention the bank uses; guessing would be a wrong number presented as a fact |
| An impossible date | `2026-02-30` is a problem row, not a crash |
| Amounts | `1,250.50`, `1.250,50`, `(120.00)`, `120.00-`, `45.00 EGP`, Arabic-Indic digits and thousands padded with spaces are all read; anything else is a problem row quoting the original text |
| Encoding | tried in order utf-8-sig, utf-8, cp1256, cp1252, and the one that worked is printed, so a mojibake file is visible rather than silently mangled |
| The bank's preamble | the lines before the header are counted and reported, not treated as data |
| Blank lines | counted, not reported as problems |
| Writing the clean file | text from the statement that starts with `=`, `+`, `-`, `@`, a tab or a carriage return is written as text (leading apostrophe) so a spreadsheet cannot run it as a formula; amounts are written as bare numbers, so a real `-45.00` stays numeric and still sums |

The last rule is the one injection route this kind of tool has: a description like
`=HYPERLINK("http://x","click")` coming from an imported file would otherwise run when the clean
file is opened in Excel or Sheets. The bundled example contains exactly that row, and a test
asserts it comes out as text while the debits beside it stay numbers.

## Command line

```bash
python3 statement_cleaner.py clean --in data/example-statement.csv --dayfirst
python3 statement_cleaner.py clean --in statement.csv --dayfirst --out clean.csv --problems problems.csv
python3 statement_cleaner.py report --in statement.csv --dayfirst --json
python3 statement_cleaner.py report --in statement.csv --lang ar
```

On the bundled example (11 data rows, three preamble lines): 7 rows read, 4 kept out, and the four
reasons are one empty description, one amount of `abc`, one impossible date `2026-02-30`, and one
row with two cells instead of four. Exit code 1, because something was kept out and said so.

## The page

`docs/index.html` does the same reading in the browser: open a statement, see the three counts, the
reasons grouped, the rows that were read, and every row that was kept out with its line number, its
reason and its cells; then download the clean CSV. Arabic right to left by default, English toggle
(`?lang=en`), `?example=1` loads the synthetic example, `?dayfirst=0` switches the date convention.
The file never leaves the page.

## What it does not do

- The page reads the file as UTF-8, which is what a browser gives it. A statement exported in a
  legacy Arabic encoding (cp1256) reads correctly through the command line, which tries the
  encodings in turn; the page will show it wrong, so that file belongs on the command line.
- The line number is the line the record starts on, counted as the file counts. A row whose
  description spans a line break therefore reports the first of its lines.

## Tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py'   # 58 tests: money, dates, clean, export, command line
node tests/test_cleaner_js.js                          # browser engine, 29 checks
python3 tests/generate_expected.py                     # rewrites tests/expected-clean.json
```

The browser suite replays `tests/expected-clean.json`, which the Python engine generates from the
example, so the page and the command line cannot disagree about which rows are readable without a
test failing. The Python suite writes its own damaged files: a cp1256 file, a semicolon file, a
header with no amount column, a row with a quoted comma, a formula description, and an ambiguous
date with and without the convention given.

## Licence

MIT.
