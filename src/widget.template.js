// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: red; icon-glyph: book;

// HSK Words: a home screen and lock screen widget that shows a new
// HSK 5–6 word every few hours. Built for the Scriptable app.
//
// Widget parameter (long-press the widget > Edit Widget > Parameter),
// optional, separated by commas:
//   quiz       hide the meaning (tap the widget to reveal it)
//   hours=N    a new word every N hours (1, 2, 3, 4, 6, 8, 12 or 24; default 3)
//   Example:   quiz, hours=2
//
// Words only change between 6 am and midnight. The word showing at midnight
// stays up overnight, and the next one appears at 6 am. To change this, edit
// FIRST_HOUR below.
//
// Word data: complete-hsk-vocabulary by Yanis Zafirópulos (MIT licence),
// https://github.com/drkameleon/complete-hsk-vocabulary
// Extra words from your own word lists and notes; meanings from CC-CEDICT
// (CC BY-SA 4.0) or from the notes themselves.
// Each word: [simplified, pinyin, meaning, HSK 3.0 level, HSK 2.0 level]
// (level 0 means the word is not in that list; 7 means HSK 3.0 levels 7–9;
// a word in neither list came from your notes).

const WORDS = /*WORDS*/[];

// ---------- Settings ----------

function parseSettings(raw) {
  const settings = { quiz: false, hours: 3 };
  for (const token of String(raw || "").toLowerCase().split(/[,\s]+/)) {
    if (token === "quiz") settings.quiz = true;
    const m = token.match(/^hours?=(\d+)$/);
    if (m && 24 % Number(m[1]) === 0) settings.hours = Number(m[1]);
  }
  return settings;
}

// ---------- Picking words ----------

// Every word is shown once, in a shuffled order, before any word repeats.
// The order depends only on the clock, so the widget and the app always agree.
// Each day has slots starting at FIRST_HOUR and then every `hours` hours until
// midnight; from midnight until FIRST_HOUR the day's last word stays up.

const FIRST_HOUR = 6; // words change from 6 am; none change between midnight and 6 am
const START = new Date(2026, 0, 1); // local midnight, 1 Jan 2026
const DAY_MS = 24 * 60 * 60 * 1000;

function mod(a, n) {
  return ((a % n) + n) % n;
}

function daysSinceStart(date) {
  const midnight = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  return Math.round((midnight - START) / DAY_MS); // round: days can be 23 or 25 h long
}

function slotsPerDay(hours) {
  return Math.ceil((24 - FIRST_HOUR) / hours); // e.g. 3 h: 6, 9, 12, 15, 18, 21
}

function slotAt(date, hours) {
  const perDay = slotsPerDay(hours);
  const day = daysSinceStart(date);
  if (date.getHours() < FIRST_HOUR) return day * perDay - 1; // overnight: yesterday's last word
  return day * perDay + Math.floor((date.getHours() - FIRST_HOUR) / hours);
}

function slotStart(slot, hours) {
  const perDay = slotsPerDay(hours);
  const day = Math.floor(slot / perDay);
  return new Date(START.getFullYear(), START.getMonth(), START.getDate() + day,
    FIRST_HOUR + mod(slot, perDay) * hours);
}

function seededRandom(seed) {
  // mulberry32
  return function () {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const orderCache = {};
function orderForCycle(cycle) {
  if (!orderCache[cycle]) {
    const random = seededRandom(20260101 + cycle);
    const order = WORDS.map((_, i) => i);
    for (let i = order.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [order[i], order[j]] = [order[j], order[i]];
    }
    orderCache[cycle] = order;
  }
  return orderCache[cycle];
}

function wordForSlot(slot) {
  const n = WORDS.length;
  const cycle = Math.floor(slot / n);
  const [hanzi, pinyin, meaning, v3, v2] = WORDS[orderForCycle(cycle)[mod(slot, n)]];
  return { hanzi, pinyin, meaning, v3, v2 };
}

function levelText(word) {
  const parts = [];
  if (word.v3) parts.push("3.0 · " + (word.v3 >= 7 ? "7–9" : word.v3));
  if (word.v2) parts.push("2.0 · " + word.v2);
  return parts.length ? "HSK " + parts.join("  ") : "From your notes";
}

function timeText(date) {
  const f = new DateFormatter();
  f.useNoDateStyle();
  f.useShortTimeStyle();
  return f.string(date);
}

// ---------- Look ----------

const C = {
  background: Color.dynamic(new Color("#FFF8F0"), new Color("#1C1C1E")),
  hanzi: Color.dynamic(new Color("#1C1C1E"), new Color("#FFFFFF")),
  accent: Color.dynamic(new Color("#C8102E"), new Color("#FF6B6B")),
  text: Color.dynamic(new Color("#3A3A3C"), new Color("#E5E5EA")),
  faint: Color.dynamic(new Color("#8E8E93"), new Color("#8E8E93")),
};

function hanziFont(size) {
  return new Font("PingFangSC-Semibold", size);
}

function hanziSize(hanzi, sizes) {
  // sizes: [1–2 characters, 3 characters, 4+ characters]
  if (hanzi.length <= 2) return sizes[0];
  if (hanzi.length === 3) return sizes[1];
  return sizes[2];
}

function addText(stack, text, font, color, lines) {
  const t = stack.addText(text);
  t.font = font;
  t.textColor = color;
  t.minimumScaleFactor = 0.5;
  if (lines) t.lineLimit = lines;
  return t;
}

// ---------- Widgets ----------

function buildWidget(family, settings, now) {
  const slot = slotAt(now, settings.hours);
  const word = wordForSlot(slot);
  const next = slotStart(slot + 1, settings.hours);
  const meaning = settings.quiz ? "Tap to see the meaning" : word.meaning;

  const w = new ListWidget();
  w.refreshAfterDate = next;

  if (family === "accessoryInline") {
    w.addText(`${word.hanzi} ${word.pinyin}` + (settings.quiz ? "" : ` · ${word.meaning}`));
    return w;
  }
  if (family === "accessoryCircular") {
    w.addAccessoryWidgetBackground = true;
    const t = w.addText(word.hanzi);
    t.font = hanziFont(hanziSize(word.hanzi, [24, 18, 14]));
    t.minimumScaleFactor = 0.4;
    t.centerAlignText();
    return w;
  }
  if (family === "accessoryRectangular") {
    const top = w.addStack();
    top.centerAlignContent();
    addText(top, word.hanzi, hanziFont(20), Color.white(), 1);
    top.addSpacer(6);
    addText(top, word.pinyin, Font.systemFont(13), Color.white(), 1);
    addText(w, meaning, Font.systemFont(12), Color.white(), 2);
    return w;
  }

  w.backgroundColor = C.background;

  if (family === "small") {
    w.setPadding(12, 14, 12, 14);
    addText(w, levelText(word), Font.mediumSystemFont(9), C.faint, 1);
    w.addSpacer();
    addText(w, word.hanzi, hanziFont(hanziSize(word.hanzi, [42, 34, 26])), C.hanzi, 1);
    addText(w, word.pinyin, Font.mediumSystemFont(14), C.accent, 1);
    w.addSpacer(4);
    addText(w, meaning, Font.systemFont(11), C.text, 2);
    w.addSpacer();
    return w;
  }

  if (family === "medium") {
    w.setPadding(14, 16, 14, 16);
    const row = w.addStack();
    row.centerAlignContent();

    const left = row.addStack();
    left.layoutVertically();
    left.size = new Size(120, 0);
    addText(left, word.hanzi, hanziFont(hanziSize(word.hanzi, [48, 38, 28])), C.hanzi, 1);
    addText(left, word.pinyin, Font.mediumSystemFont(15), C.accent, 1);

    row.addSpacer(12);

    const right = row.addStack();
    right.layoutVertically();
    addText(right, meaning, Font.systemFont(14), C.text, 4);
    right.addSpacer(8);
    addText(right, levelText(word), Font.mediumSystemFont(10), C.faint, 1);
    addText(right, "Next word at " + timeText(next), Font.systemFont(10), C.faint, 1);
    row.addSpacer();
    return w;
  }

  // large and extraLarge: the current word, then the previous few.
  w.setPadding(16, 18, 16, 18);
  addText(w, levelText(word), Font.mediumSystemFont(11), C.faint, 1);
  w.addSpacer(4);
  addText(w, word.hanzi, hanziFont(hanziSize(word.hanzi, [56, 48, 38])), C.hanzi, 1);
  addText(w, word.pinyin, Font.mediumSystemFont(18), C.accent, 1);
  w.addSpacer(4);
  addText(w, meaning, Font.systemFont(15), C.text, 3);
  w.addSpacer(12);
  addText(w, "EARLIER", Font.semiboldSystemFont(10), C.faint, 1);
  w.addSpacer(4);
  for (let i = 1; i <= 4; i++) {
    const old = wordForSlot(slot - i);
    const line = w.addStack();
    line.centerAlignContent();
    addText(line, old.hanzi, hanziFont(17), C.hanzi, 1);
    line.addSpacer(8);
    addText(line, old.pinyin, Font.systemFont(13), C.accent, 1);
    line.addSpacer(8);
    addText(line, old.meaning, Font.systemFont(12), C.text, 1);
    line.addSpacer();
    w.addSpacer(3);
  }
  w.addSpacer();
  return w;
}

// ---------- In the app ----------

function dictionaryUrl(hanzi) {
  return "https://www.mdbg.net/chinese/dictionary?page=worddict&wdqb=" + encodeURIComponent(hanzi);
}

async function showList(settings, now) {
  const slot = slotAt(now, settings.hours);
  const table = new UITable();
  table.showSeparators = true;

  const header = new UITableRow();
  header.isHeader = true;
  header.addText("HSK 5–6 words", `A new word every ${settings.hours} h from ${FIRST_HOUR}:00 to midnight · tap a word for its dictionary page`);
  table.addRow(header);

  for (let i = 0; i < 12; i++) {
    const word = wordForSlot(slot - i);
    const row = new UITableRow();
    row.height = 76;
    row.cellSpacing = 12;
    const h = row.addText(word.hanzi);
    h.titleFont = hanziFont(28);
    h.widthWeight = 30;
    const detail = row.addText(`${word.pinyin}${i === 0 ? "   (now)" : ""}`, `${word.meaning}\n${levelText(word)}`);
    detail.titleFont = Font.mediumSystemFont(15);
    detail.titleColor = C.accent;
    detail.subtitleFont = Font.systemFont(13);
    detail.widthWeight = 70;
    row.dismissOnSelect = false;
    row.onSelect = () => Safari.open(dictionaryUrl(word.hanzi));
    table.addRow(row);
  }

  const preview = new UITableRow();
  preview.addText("Preview the medium widget");
  preview.dismissOnSelect = false;
  preview.onSelect = () => buildWidget("medium", settings, new Date()).presentMedium();
  table.addRow(preview);

  await table.present();
}

// ---------- Run ----------

const settings = parseSettings(args.widgetParameter);
const now = new Date();

if (config.runsInWidget) {
  Script.setWidget(buildWidget(config.widgetFamily, settings, now));
} else if (config.runsInApp) {
  await showList(settings, now);
} else {
  await buildWidget("medium", settings, now).presentMedium();
}
Script.complete();
