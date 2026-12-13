/* The browser engine must agree with the Python one about the example file.
   Run with:  node tests/test_cleaner_js.js */
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');

const cleaner = require(path.join(__dirname, '..', 'docs', 'cleaner.js'));
const expected = require(path.join(__dirname, 'expected-clean.json'));
const text = fs.readFileSync(path.join(__dirname, '..', 'data', 'example-statement.csv'), 'utf8');

let checks = 0;
function is(actual, want, message) {
  assert.deepStrictEqual(actual, want, message);
  checks += 1;
}

const result = cleaner.cleanText(text, true);
is(result.delimiter, expected.delimiter, 'delimiter');
is(result.preamble, expected.preamble, 'preamble lines');
is(result.blank, expected.blank, 'blank lines');
is(result.kept.map((row) => [row.lineNo, row.date, row.description,
                             cleaner.centsToText(row.cents),
                             row.balance === null ? null : cleaner.centsToText(row.balance)]),
   expected.kept.map((row) => [row.line, row.date, row.description, row.amount, row.balance]),
   'kept rows agree with the Python engine');
is(result.problems.map((problem) => problem.lineNo), expected.problem_lines,
   'the same rows are kept out');
is(result.problems.map((problem) => problem.cells), expected.problems.map((p) => p.cells),
   'the problem cells are kept as they came');

// The export guard: a formula becomes text, a debit stays a number.
const exported = cleaner.toCsv(result.kept);
is(exported.split('\n')[0], 'date,description,amount,balance', 'header');
is(exported.includes("'=HYPERLINK"), true, 'a formula description is neutralised');
is(exported.includes('\n2026-12-01,سوبر ماركت تجريبي,-245.50,10754.50'), true,
   'a debit is written as a number');
is(cleaner.safeText('=1+1'), "'=1+1", 'equals is neutralised');
is(cleaner.safeText('-cmd'), "'-cmd", 'a leading minus in text is neutralised');
is(cleaner.safeText('قهوة'), 'قهوة', 'ordinary text is untouched');

// Amounts and dates, the same rules as the Python parser.
is(cleaner.centsToText(cleaner.parseAmount('1,250.50')), '1250.50', 'thousands');
is(cleaner.centsToText(cleaner.parseAmount('1.250,50')), '1250.50', 'european');
is(cleaner.centsToText(cleaner.parseAmount('(45.00)')), '-45.00', 'parentheses are a debit');
is(cleaner.centsToText(cleaner.parseAmount('0.005')), '0.01', 'half a piastre rounds up');
is(cleaner.parseDate('2026-12-01', null), '2026-12-01', 'iso date');
is(cleaner.parseDate('25/12/2026', null), '2026-12-25', 'an unambiguous day-first date');

let ambiguous = null;
try { cleaner.parseDate('03/04/2026', null); } catch (error) { ambiguous = error.code; }
is(ambiguous, 'date_ambiguous', 'an ambiguous date is refused, not guessed');
is(cleaner.parseDate('03/04/2026', true), '2026-04-03', 'dayfirst settles it');

is(cleaner.safeText('  =1+1'), "'  =1+1", 'leading spaces do not hide a formula');

// A quoted field may hold the delimiter and a line break; the row stays one row
// and the line numbers after it still point at the line in the file.
const tricky = 'date,description,amount\n2026-12-01,"قهوة, كبيرة\nسطر تاني",-10.00\n2026-12-02,شاي,abc\n';
const trickyResult = cleaner.cleanText(tricky, true);
is(trickyResult.kept.length, 1, 'the quoted row is kept');
is(trickyResult.kept[0].description, 'قهوة, كبيرة\nسطر تاني', 'the newline stays inside the field');
is(trickyResult.problems.map((p) => p.lineNo), [4], 'the next problem still names its own line');

const semicolons = 'date;description;amount\n2026-12-01;"قهوة; كبيرة";-10.00\n';
is(cleaner.cleanText(semicolons, true).delimiter, ';', 'a separator inside quotes does not win the vote');

// An unreadable balance keeps the payment and says what is missing.
const warned = 'date,description,amount,balance\n2026-12-01,قهوة,-10.00,n/a\n';
const warnedResult = cleaner.cleanText(warned, true);
is(warnedResult.kept.length, 1, 'a real payment is not lost over a balance');
is(warnedResult.warnings.map((w) => w.lineNo), [2], 'the warning names the line');
is(warnedResult.problems.length, 0, 'the row is not a problem');

let missingColumn = null;
try { cleaner.cleanText('date,description\n2026-12-01,قهوة\n', null); }
catch (error) { missingColumn = error.code; }
is(missingColumn, 'missing_columns', 'a header without an amount is refused');

console.log('browser engine: ' + checks + ' checks passed');
