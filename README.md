# HSK Words widget

An iPhone home screen and lock screen widget that shows a new HSK 5–6 word
every 3 hours: the characters (simplified), pinyin, meaning and HSK level.
It runs in [Scriptable](https://apps.apple.com/app/scriptable/id1405459188),
a free app, so it needs no Mac, no developer account and no internet
connection once it's installed.

## Words

5,829 words: everything in level 5 or 6 of any of these lists:

- HSK 3.0 (2021), levels 5 and 6
- the newer revision of the HSK 3.0 list, levels 5 and 6
- HSK 2.0, levels 5 and 6

Each word's label shows its level in both systems, for example
`HSK 3.0 · 5  2.0 · 6`. If a word is only in one system, only that level is shown.

Every word is shown once, in shuffled order, before any word repeats
(about two years at one word every 3 hours).

## Install on your iPhone

1. Install **Scriptable** from the App Store (free).
2. Copy the whole of [`dist/HSK Words.js`](dist/HSK%20Words.js).
3. In Scriptable, tap **+**, paste, then tap the title at the top and rename
   the script to `HSK Words`. Tap **Done**.
4. Run it once by tapping it. You'll see the current and recent words.
5. Go to your home screen, long-press an empty spot, tap **Edit** > **Add Widget**,
   pick **Scriptable**, and choose a size.
6. Long-press the new widget > **Edit Widget** > set **Script** to `HSK Words`.

For the lock screen: long-press the lock screen > **Customize** > **Lock Screen**,
tap the widget area, add Scriptable, then tap it and choose `HSK Words`.

### Options

In **Edit Widget**, the **Parameter** field accepts (comma-separated):

| Option | What it does |
|---|---|
| `quiz` | hides the meaning; tap the widget to see it |
| `hours=N` | a new word every N hours: 1, 2, 3, 4, 6, 8, 12 or 24 (default 3) |

Example: `quiz, hours=2`

### Tapping the widget

This opens Scriptable with the current word and the 11 before it. Tap a word
to open its MDBG dictionary page (more readings, example sentences, audio).

### Sizes

- **Small:** characters, pinyin, short meaning
- **Medium:** characters, pinyin, meaning, level, time of the next word
- **Large:** current word plus the 4 before it
- **Lock screen:** rectangular, inline and circular

iOS decides when to refresh widgets, so a new word may appear a few minutes
after the hour.

## Rebuilding the word list

```bash
git clone --depth 1 https://github.com/drkameleon/complete-hsk-vocabulary /tmp/hsk
```

```bash
python3 scripts/build.py /tmp/hsk/complete.json
```

This writes `dist/HSK Words.js` from `src/widget.template.js`.
Edit the template, not the file in `dist/`.

## Credits

Word data: [complete-hsk-vocabulary](https://github.com/drkameleon/complete-hsk-vocabulary)
by Yanis Zafirópulos, MIT licence. Definitions come from
[CC-CEDICT](https://cc-cedict.org/wiki/), CC BY-SA 4.0.
