/* The browser engine: the same reading rules as the Python package, so the page
   and the command line agree about which rows are readable. Nothing here sends
   the statement anywhere; the file is read in the page and never leaves it. */
'use strict';

const MONTHS = {
  jan: 1, january: 1, feb: 2, february: 2, mar: 3, march: 3, apr: 4, april: 4,
  may: 5, jun: 6, june: 6, jul: 7, july: 7, aug: 8, august: 8, sep: 9, sept: 9,
  september: 9, oct: 10, october: 10, nov: 11, november: 11, dec: 12, december: 12,
};

const ARABIC_DIGITS = { '\u0660': '0', '\u0661': '1', '\u0662': '2', '\u0663': '3', '\u0664': '4',
  '\u0665': '5', '\u0666': '6', '\u0667': '7', '\u0668': '8', '\u0669': '9',
  '\u06f0': '0', '\u06f1': '1', '\u06f2': '2', '\u06f3': '3', '\u06f4': '4',
  '\u06f5': '5', '\u06f6': '6', '\u06f7': '7', '\u06f8': '8', '\u06f9': '9',
  '\u066b': '.', '\u066c': ',' };

const DATE_ALIASES = ['date', 'transaction date', 'value date', 'التاريخ', 'تاريخ العملية'];
const DESCRIPTION_ALIASES = ['description', 'details', 'narrative', 'البيان', 'التفاصيل'];
const AMOUNT_ALIASES = ['amount', 'value', 'المبلغ', 'القيمة'];
const BALANCE_ALIASES = ['balance', 'الرصيد'];

/* Errors carry a code and the offending text, so the page can say the same
   thing in whichever language it is showing. */
function problemError(code, detail) {
  const error = new Error(code);
  error.code = code;
  error.detail = detail === undefined ? '' : String(detail);
  return error;
}

function normalise(text) {
  let out = '';
  for (const char of String(text)) out += ARABIC_DIGITS[char] || char;
  return out.replace(/(EGP|USD|EUR|ج\.م|جنيه|LE|\$|€)\s*$/i, '').trim().replace(/[\s\u00a0\u202f]/g, '');
}

function parseAmount(text) {
  const raw = text === null || text === undefined ? '' : String(text);
  let body = normalise(raw);
  if (!body) throw problemError('amount_empty', raw);
  let negative = false;
  if (body.startsWith('(') && body.endsWith(')')) { negative = true; body = body.slice(1, -1); }
  if (body.endsWith('-')) { negative = true; body = body.slice(0, -1); }
  if (body.startsWith('-')) { negative = true; body = body.slice(1); }
  if (body.startsWith('+')) body = body.slice(1);
  if (!body) throw problemError('amount_no_digits', raw);

  const lastComma = body.lastIndexOf(',');
  const lastDot = body.lastIndexOf('.');
  if (lastComma !== -1 && lastDot !== -1) {
    const decimal = lastComma > lastDot ? ',' : '.';
    const thousands = decimal === ',' ? '.' : ',';
    body = body.split(thousands).join('').split(decimal).join('.');
  } else if (lastComma !== -1 || lastDot !== -1) {
    const sep = lastComma !== -1 ? ',' : '.';
    const at = body.lastIndexOf(sep);
    const head = body.slice(0, at);
    const tail = body.slice(at + 1);
    // One separator with three digits after it and a short non-zero head is a
    // thousands separator; a leading zero keeps it a decimal point.
    if (tail.length === 3 && /^\d+$/.test(head) && head !== '0' && head.length <= 3
        && !head.includes(sep)) {
      body = body.split(sep).join('');
    } else {
      body = sep === ',' ? body.split(',').join('.') : body;
    }
  }
  if (!/^[0-9]+(\.[0-9]+)?$/.test(body)) throw problemError('amount_not_number', raw);
  const [whole, frac = ''] = body.split('.');
  const padded = (frac + '00').slice(0, 2);
  let cents = BigInt(whole) * 100n + BigInt(padded);
  if (frac.length > 2 && Number(frac[2]) >= 5) cents += 1n;
  return negative ? -cents : cents;
}

function centsToText(cents) {
  const negative = cents < 0n;
  const abs = negative ? -cents : cents;
  return (negative ? '-' : '') + (abs / 100n).toString() + '.' + (abs % 100n).toString().padStart(2, '0');
}

function isoDate(year, month, day, raw) {
  const date = new Date(Date.UTC(year, month - 1, day));
  if (date.getUTCFullYear() !== year || date.getUTCMonth() !== month - 1 || date.getUTCDate() !== day) {
    throw problemError('date_not_real', raw);
  }
  const pad = (value) => String(value).padStart(2, '0');
  return year + '-' + pad(month) + '-' + pad(day);
}

function fullYear(text) {
  const year = Number(text);
  if (year < 100) return year < 70 ? 2000 + year : 1900 + year;
  return year;
}

function parseDate(text, dayfirst) {
  const raw = text === null || text === undefined ? '' : String(text).trim();
  if (!raw) throw problemError('date_empty', raw);
  let match = /^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/.exec(raw);
  if (match) return isoDate(Number(match[1]), Number(match[2]), Number(match[3]), raw);

  match = /^(\d{1,2})[ -]([A-Za-z]{3,9})[ -](\d{2,4})$/.exec(raw);
  if (match) {
    const month = MONTHS[match[2].toLowerCase()];
    if (!month) throw problemError('date_unknown_month', raw);
    return isoDate(fullYear(match[3]), month, Number(match[1]), raw);
  }

  match = /^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})$/.exec(raw);
  if (match) {
    const a = Number(match[1]);
    const b = Number(match[2]);
    const year = fullYear(match[3]);
    if (a > 12 && b > 12) throw problemError('date_two_above_12', raw);
    if (a > 12) return isoDate(year, b, a, raw);
    if (b > 12) return isoDate(year, a, b, raw);
    if (dayfirst === null || dayfirst === undefined) {
      throw problemError('date_ambiguous', raw);
    }
    return dayfirst ? isoDate(year, b, a, raw) : isoDate(year, a, b, raw);
  }
  throw problemError('date_unknown', raw);
}

/* A CSV reader that reads the whole file, not one line at a time: a quoted
   field may contain the delimiter and even a line break, and both must stay
   inside that field. lineNo is the physical line the record starts on, so a
   problem still points at the line the person sees in their statement. */
function readRows(text, delimiter) {
  const source = String(text).replace(/^\ufeff/, '');
  const rows = [];
  let cells = [];
  let cell = '';
  let quoted = false;
  let started = false;
  let lineNo = 1;
  let rowLine = 1;
  for (let i = 0; i < source.length; i += 1) {
    const char = source[i];
    if (quoted) {
      if (char === '"' && source[i + 1] === '"') { cell += '"'; i += 1; }
      else if (char === '"') quoted = false;
      else { if (char === '\n') lineNo += 1; cell += char; }
    } else if (char === '"') { quoted = true; started = true; }
    else if (char === delimiter) { cells.push(cell); cell = ''; started = true; }
    else if (char === '\n' || char === '\r') {
      if (char === '\r' && source[i + 1] === '\n') i += 1;
      cells.push(cell);
      rows.push({ lineNo: rowLine, cells });
      cells = []; cell = ''; started = false;
      lineNo += 1; rowLine = lineNo;
    } else { cell += char; started = true; }
  }
  if (started || cells.length || cell !== '') {
    cells.push(cell);
    rows.push({ lineNo: rowLine, cells });
  }
  return rows;
}

/* Which separator this file uses, counted outside quoted fields so a semicolon
   inside a description cannot win the vote. */
function pickDelimiter(text) {
  const source = String(text).replace(/^\ufeff/, '');
  const counts = new Map([',', ';', '\t', '|'].map((d) => [d, 0]));
  let quoted = false;
  let lines = 1;
  for (let i = 0; i < source.length; i += 1) {
    const char = source[i];
    if (quoted) {
      if (char === '"' && source[i + 1] === '"') i += 1;
      else if (char === '"') quoted = false;
      continue;
    }
    if (char === '"') { quoted = true; continue; }
    if (char === '\n') { lines += 1; if (lines > 20) break; continue; }
    if (counts.has(char)) counts.set(char, counts.get(char) + 1);
  }
  let best = ',';
  let bestCount = 0;
  counts.forEach((count, candidate) => {
    if (count > bestCount) { best = candidate; bestCount = count; }
  });
  return bestCount > 0 ? best : ',';
}

function keyOf(cell) {
  return cell.trim().toLowerCase().replace(/_/g, ' ').replace(/\s+/g, ' ');
}

function columnIndex(header, aliases) {
  const keys = header.map(keyOf);
  for (const alias of aliases) {
    const at = keys.indexOf(alias);
    if (at !== -1) return at;
  }
  return -1;
}

function cleanText(text, dayfirst) {
  const delimiter = pickDelimiter(text);
  const rows = readRows(text, delimiter);
  let headerAt = -1;
  for (let i = 0; i < rows.length; i += 1) {
    const keys = rows[i].cells.map(keyOf);
    const known = [DATE_ALIASES, DESCRIPTION_ALIASES, AMOUNT_ALIASES]
      .filter((group) => group.some((alias) => keys.includes(alias))).length;
    if (known >= 2) { headerAt = i; break; }
  }
  if (headerAt === -1) throw problemError('no_header', '');

  const header = rows[headerAt].cells;
  const columns = {
    date: columnIndex(header, DATE_ALIASES),
    description: columnIndex(header, DESCRIPTION_ALIASES),
    amount: columnIndex(header, AMOUNT_ALIASES),
    balance: columnIndex(header, BALANCE_ALIASES),
  };
  const missing = ['date', 'description', 'amount'].filter((name) => columns[name] === -1);
  if (missing.length) {
    throw problemError('missing_columns', missing.join('|') + '::' + header.join(','));
  }

  const kept = [];
  const problems = [];
  const warnings = [];
  let blank = 0;
  const width = header.length;
  for (let i = headerAt + 1; i < rows.length; i += 1) {
    const { lineNo, cells } = rows[i];
    if (!cells.some((cell) => cell.trim())) { blank += 1; continue; }
    if (cells.length !== width || cells.filter((cell) => cell.trim()).length < 3) {
      problems.push({ lineNo, code: 'column_count', detail: width + '|' + cells.length, cells });
      continue;
    }
    const trimmed = cells.map((cell) => cell.trim());
    const at = (name) => (columns[name] === -1 ? '' : (trimmed[columns[name]] || ''));
    let date;
    try {
      date = parseDate(at('date'), dayfirst);
    } catch (error) {
      problems.push({ lineNo, code: error.code || 'date_unknown', detail: error.detail || '', cells: trimmed });
      continue;
    }
    let cents;
    try {
      cents = parseAmount(at('amount'));
    } catch (error) {
      problems.push({ lineNo, code: error.code || 'amount_not_number', detail: error.detail || '', cells: trimmed });
      continue;
    }
    const description = at('description');
    if (!description) {
      problems.push({ lineNo, code: 'description_empty', detail: '', cells: trimmed });
      continue;
    }
    let balance = null;
    if (columns.balance !== -1 && at('balance')) {
      try {
        balance = parseAmount(at('balance'));
      } catch (error) {
        // The payment is readable and belongs in the total; the balance is a
        // warning, not a reason to throw the row away.
        warnings.push({ lineNo, code: 'balance_bad', detail: error.detail || '', cells: trimmed });
      }
    }
    kept.push({ lineNo, date, description, cents, balance });
  }
  return { delimiter, kept, problems, warnings, blank, preamble: rows.slice(0, headerAt).filter((row) => row.cells.some((cell) => cell.trim())).length };
}

/* A cell that a spreadsheet would run as a formula is written as text; a
   number, negative sign included, stays a number. */
function formulaRisk(text) {
  // Leading spaces are dropped by Excel before it decides, so they are dropped
  // here too; a tab is itself one of the prefixes that gets a spreadsheet going.
  return /^[=+\-@\t\r]/.test(String(text || '').replace(/^\ufeff/, '').replace(/^[ \r\n]+/, ''));
}

function safeText(text) {
  const cleaned = String(text || '').replace(/[\r\n]+/g, ' ');
  return formulaRisk(cleaned) ? "'" + cleaned : cleaned;
}

function csvCell(value) {
  const text = String(value);
  return /[",\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
}

function toCsv(kept) {
  const lines = ['date,description,amount,balance'];
  for (const row of kept) {
    lines.push([row.date, csvCell(safeText(row.description)), centsToText(row.cents),
                row.balance === null ? '' : centsToText(row.balance)].join(','));
  }
  return lines.join('\n') + '\n';
}

const cleaner = { parseAmount, centsToText, parseDate, cleanText, formulaRisk, safeText, toCsv, problemError };

if (typeof module !== 'undefined' && module.exports) {
  module.exports = cleaner;
}
