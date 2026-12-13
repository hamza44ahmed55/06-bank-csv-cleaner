/* Page wiring. The file is read in the page with FileReader and never sent
   anywhere: there is no fetch, no XHR, and no telemetry in this script. */
'use strict';

const TEXT = {
  ar: {
    title: 'منضّف كشف الحساب',
    subtitle: 'كشوف البنك بتوصل بسطور مكسورة توقّف أي شغل عليها. ده بيقرا اللي يتقرا، ويقولك كل سطر اتستبعد ليه ورقمه، بدل ما يضيع.',
    open: 'افتح كشف حساب',
    example: 'جرّب مثال',
    privacy: 'الملف بيتقرا جوه الصفحة بس. مفيش أي حاجة بتترفع أو بتتبعت لأي مكان.',
    summary: 'النتيجة',
    rows: 'سطور', kept: 'اتقرأ', out: 'اتستبعد',
    download: 'نزّل الملف النظيف',
    keptHeading: 'السطور اللي اتقرت',
    problemsHeading: 'السطور اللي اتستبعدت',
    reasons: 'أسباب الاستبعاد',
    warnings: 'سطور اتقرأت مع تنبيه',
    line: 'سطر',
    foot: 'الملف النظيف بيتكتب بنفس ترتيب الأعمدة، وأي نص جاي من الكشف بيتكتب كنص عشان ما يتحولش لمعادلة في إكسل.',
    empty: 'مفيش سطور.',
    needFile: 'اختار ملف كشف حساب الأول.',
    readFailed: 'مقدرتش أقرا الملف ده.',
    exampleNote: 'ده مثال مُختلَق بالكامل، مفيش أي بيانات حقيقية.',
    lang: 'EN',
    truncated: 'بنعرض أول 40 سطر.',
    reasonsByCode: {
      amount_empty: () => 'المبلغ فاضي',
      amount_no_digits: (d) => 'المبلغ ' + d + ' مفيهوش أرقام',
      amount_not_number: (d) => 'المبلغ ' + d + ' مش رقم',
      date_empty: () => 'التاريخ فاضي',
      date_not_real: (d) => 'التاريخ ' + d + ' مش يوم حقيقي',
      date_unknown_month: (d) => 'التاريخ ' + d + ' فيه شهر مش معروف',
      date_two_above_12: (d) => 'التاريخ ' + d + ' فيه رقمين أكبر من 12',
      date_ambiguous: (d) => 'التاريخ ' + d + ' يتقرا بطريقتين: يوم/شهر أو شهر/يوم',
      date_unknown: (d) => 'التاريخ ' + d + ' مش بصيغة معروفة',
      description_empty: () => 'البيان فاضي',
      column_count: (d) => 'متوقع ' + d.split('|')[0] + ' أعمدة، اتلقى ' + d.split('|')[1],
      balance_bad: (d) => 'الرصيد مش رقم: ' + d,
      no_header: () => 'مفيش سطر عناوين: لازم سطر فيه تاريخ وبيان ومبلغ',
      missing_columns: (d) => 'العناوين ناقصة عمود ' + d.split('::')[0].split('|').join(' أو '),
    },
  },
  en: {
    title: 'Statement cleaner',
    subtitle: 'Bank exports arrive with broken rows that stop every script. This reads the rows it can, and tells you the line number and reason for every row it could not, instead of dropping them.',
    open: 'Open a statement',
    example: 'Try the example',
    privacy: 'The file is read inside this page. Nothing is uploaded and nothing is sent anywhere.',
    summary: 'Result',
    rows: 'Rows', kept: 'Read', out: 'Kept out',
    download: 'Download the clean file',
    keptHeading: 'Rows that were read',
    problemsHeading: 'Rows that were kept out',
    reasons: 'Why rows were kept out',
    warnings: 'Rows kept with a warning',
    line: 'line',
    foot: 'The clean file keeps the same column order, and any text that came from the statement is written as text so a spreadsheet cannot run it as a formula.',
    empty: 'No rows.',
    needFile: 'Choose a statement file first.',
    readFailed: 'That file could not be read.',
    exampleNote: 'This example is entirely synthetic: no real data.',
    lang: 'ع',
    truncated: 'Showing the first 40 rows.',
    reasonsByCode: {
      amount_empty: () => 'the amount is empty',
      amount_no_digits: (d) => 'the amount "' + d + '" has no digits',
      amount_not_number: (d) => 'the amount "' + d + '" is not a number',
      date_empty: () => 'the date is empty',
      date_not_real: (d) => 'the date "' + d + '" is not a real calendar date',
      date_unknown_month: (d) => 'the date "' + d + '" has an unknown month',
      date_two_above_12: (d) => 'the date "' + d + '" has two numbers above 12',
      date_ambiguous: (d) => 'the date "' + d + '" reads two ways: day/month or month/day',
      date_unknown: (d) => 'the date "' + d + '" is not a format this tool knows',
      description_empty: () => 'the description is empty',
      column_count: (d) => 'expected ' + d.split('|')[0] + ' columns, found ' + d.split('|')[1],
      balance_bad: (d) => 'the balance is not a number: ' + d,
      no_header: () => 'no header row: a row naming a date, a description and an amount',
      missing_columns: (d) => 'the header has no ' + d.split('::')[0].split('|').join(' or ') + ' column',
    },
  },
};

/* Synthetic only: made up names, amounts and dates, nothing from a real account. */
const EXAMPLE_CSV = [
  'بيان حساب تجريبي — كل الأسماء والمبالغ في هذا الملف مُختلَقة للعرض فقط',
  'Synthetic statement for the demo. No real account, name, or amount appears here.',
  'Account: 0000-0000-0000 (synthetic), currency: EGP',
  'date,description,amount,balance',
  '2026-12-01,سوبر ماركت تجريبي,-245.50,10754.50',
  '2026-12-02,مرتب تجريبي,"3,000.00",13754.50',
  '2026-12-02,مطعم تجريبي,(120.00),13634.50',
  '2026-12-03,ATM تجريبي,-500.00,13134.50',
  '2026-12-04,,"-75.00",13059.50',
  '2026-12-05,مخبز تجريبي,abc,13059.50',
  '2026-02-30,سداد تجريبي,-300.00,12759.50',
  '2026-12-06,"=HYPERLINK(""http://example.invalid"",""اضغط"")",-1.00,12746.50',
  '2026-12-07,كاش تجريبي,"-1.250,50",11495.50',
  '2026-12-08,شراء تجريبي,"1,250.50",10245.00',
  '2026-12-09,سداد قرض تجريبي',
].join('\n') + '\n';

const state = { lang: 'ar', result: null, dayfirst: true, synthetic: false };

const $ = (id) => document.getElementById(id);
const T = () => TEXT[state.lang];
const reasonText = (problem) => {
  const build = T().reasonsByCode[problem.code];
  return build ? build(problem.detail || '') : problem.reason || problem.code;
};
const money = (cents) => {
  const number = '\u2066' + cleaner.centsToText(cents) + '\u2069';
  return state.lang === 'ar' ? number + ' ج.م' : 'EGP ' + cleaner.centsToText(cents);
};

function applyLanguage() {
  document.documentElement.lang = state.lang;
  document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
  document.title = T().title;
  $('title').textContent = T().title;
  $('subtitle').textContent = T().subtitle;
  $('open-text').textContent = T().open;
  $('example-btn').textContent = T().example;
  $('privacy').textContent = T().privacy;
  $('summary-heading').textContent = T().summary;
  $('l-rows').textContent = T().rows;
  $('l-kept').textContent = T().kept;
  $('l-out').textContent = T().out;
  $('download-btn').textContent = T().download;
  $('kept-heading').textContent = T().keptHeading;
  $('problems-heading').textContent = T().problemsHeading;
  $('foot').textContent = T().foot;
  $('lang-btn').textContent = T().lang;
  render();
}

function render() {
  const result = state.result;
  const note = $('note');
  note.textContent = state.synthetic ? T().exampleNote : '';
  if (!result) {
    ['summary-card', 'kept-card', 'problems-card'].forEach((id) => $(id).classList.add('hidden'));
    return;
  }
  ['summary-card', 'kept-card', 'problems-card'].forEach((id) => $(id).classList.remove('hidden'));
  $('s-rows').textContent = String(result.kept.length + result.problems.length);
  $('s-kept').textContent = String(result.kept.length);
  $('s-out').textContent = String(result.problems.length);

  const reasons = $('reasons');
  reasons.textContent = '';
  const counts = new Map();
  for (const problem of result.problems) {
    const text = reasonText(problem);
    counts.set(text, (counts.get(text) || 0) + 1);
  }
  if (counts.size) {
    const heading = document.createElement('li');
    heading.className = 'caption';
    heading.textContent = T().reasons;
    reasons.appendChild(heading);
    [...counts.entries()].sort((a, b) => b[1] - a[1]).forEach(([reason, count]) => {
      const item = document.createElement('li');
      const text = document.createElement('span');
      text.textContent = reason;
      const number = document.createElement('span');
      number.textContent = String(count);
      item.append(text, number);
      reasons.appendChild(item);
    });
  }

  const warnHost = $('reasons');
  if (result.warnings && result.warnings.length) {
    const caption = document.createElement('li');
    caption.className = 'caption';
    caption.textContent = T().warnings;
    warnHost.appendChild(caption);
    result.warnings.forEach((warning) => {
      const item = document.createElement('li');
      const text = document.createElement('span');
      text.textContent = T().line + ' ' + warning.lineNo + ': ' + reasonText(warning);
      const number = document.createElement('span');
      number.textContent = '1';
      item.append(text, number);
      warnHost.appendChild(item);
    });
  }

  const keptHost = $('kept');
  keptHost.textContent = '';
  if (!result.kept.length) {
    const empty = document.createElement('p');
    empty.className = 'empty';
    empty.textContent = T().empty;
    keptHost.appendChild(empty);
  }
  result.kept.slice(0, 40).forEach((row) => {
    const line = document.createElement('div');
    line.className = 'row';
    const what = document.createElement('span');
    what.className = 'what';
    const name = document.createElement('bdi');
    name.textContent = cleaner.safeText(row.description).replace(/^'/, '');
    const small = document.createElement('small');
    small.textContent = row.date;
    what.append(name, small);
    const amount = document.createElement('span');
    amount.className = 'amount';
    amount.textContent = money(row.cents);
    line.append(what, amount);
    keptHost.appendChild(line);
  });
  if (result.kept.length > 40) {
    const more = document.createElement('p');
    more.className = 'empty';
    more.textContent = T().truncated;
    keptHost.appendChild(more);
  }

  const problemsHost = $('problems');
  problemsHost.textContent = '';
  if (!result.problems.length) {
    const empty = document.createElement('p');
    empty.className = 'empty';
    empty.textContent = T().empty;
    problemsHost.appendChild(empty);
  }
  result.problems.forEach((problem) => {
    const box = document.createElement('div');
    box.className = 'problem';
    const head = document.createElement('b');
    head.textContent = T().line + ' ' + problem.lineNo + ': ' + reasonText(problem);
    const cells = document.createElement('code');
    cells.textContent = problem.cells.join(' | ');
    box.append(head, cells);
    problemsHost.appendChild(box);
  });
}

function analyse(text, synthetic) {
  const note = $('note');
  try {
    state.result = cleaner.cleanText(text, state.dayfirst);
    state.synthetic = Boolean(synthetic);
    note.textContent = '';
    render();
  } catch (error) {
    state.result = null;
    note.textContent = error.code ? reasonText(error) : error.message;
    render();
  }
}

function readFile(file) {
  const reader = new FileReader();
  reader.onload = () => analyse(String(reader.result), false);
  reader.onerror = () => { $('note').textContent = T().readFailed; };
  reader.readAsText(file, 'utf-8');
}

function download() {
  if (!state.result) return;
  const blob = new Blob([cleaner.toCsv(state.result.kept)], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'statement-clean.csv';
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function init() {
  const wanted = new URLSearchParams(window.location.search).get('lang');
  if (wanted === 'en' || wanted === 'ar') state.lang = wanted;
  const dayfirst = new URLSearchParams(window.location.search).get('dayfirst');
  if (dayfirst === '0') state.dayfirst = false;
  $('file-input').addEventListener('change', (event) => {
    const file = event.target.files[0];
    if (file) readFile(file);
    event.target.value = '';
  });
  $('example-btn').addEventListener('click', () => analyse(EXAMPLE_CSV, true));
  $('download-btn').addEventListener('click', download);
  $('lang-btn').addEventListener('click', () => {
    state.lang = state.lang === 'ar' ? 'en' : 'ar';
    applyLanguage();
  });
  // ?example=1 opens the page on the bundled synthetic example.
  if (new URLSearchParams(window.location.search).get('example') === '1') {
    analyse(EXAMPLE_CSV, true);
  }
  applyLanguage();
}

document.addEventListener('DOMContentLoaded', init);
