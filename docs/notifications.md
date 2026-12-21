# Randomized break notifications

Each eye-break reminder shows a random verified quote (title = author, body = italic quote) and a freshly generated image, because notifications that never change are quickly tuned out.

## Evidence and limits
Attention to repeated warnings drops with repetition (habituation); "polymorphic" warnings that change appearance hold attention longer (Vance, Anderson et al., CHI 2017 fMRI study; MISQ 2018 three-week field study). Those studies used security pop-ups, so applying the idea to eye-break reminders is a plausible transfer, not proven. With quote-only text the instruction is no longer written out: enable "Also add a short look-far-away line" (`show_instruction`) if you want it.

## What GNOME 42 allows
Server capabilities: actions, body, body-markup, icon-static, persistence, sound. We set a per-notification image (`app_icon` path and the `image-path` hint), title and markup body. Layout, colours, size and position of the banner are not controllable.

## Quotes (`sparkle/data/quotes.json`)
Schema: `text, author, field (science|philosophy|leader|writer|other), source, year, verified`. 97 shipped (71% science), each checked against a source page by a fact-checking pass; 30 drafted quotes were dropped as misattributed or unverifiable (log: `tools/quotes/dropped.json`). Translations are named in `source`; some wordings are the exact original rather than the popular paraphrase on purpose (e.g. Durant, not Aristotle; the Churchill "never give in" sentence in full). Max 170 characters.
- Rebuild: edit `tools/quotes/batchN.json`, record verdicts in `verdictN.json`, run `python3 tools/build_quotes.py`.
- Your own quotes: `~/.config/sparkle/quotes.json`, same schema (only `text` and `author` required); merged automatically.
- Selection: weighted shuffle bag (65% science while available), no repeat until all shown; state in `~/.local/state/sparkle/quotes_seen.json`.

## Images (`sparkle/notify_art.py`)
128x128 PNG rendered with pycairo: random-hue gradient + stars + glow, one of 14 science glyphs (atom, DNA, planet, moon and star, eye, bulb, flask, compass, comet, galaxy, sun, leaf, prism, mountain). Cached in `~/.cache/sparkle/notif/` (last 20 kept). Review all with `python -m sparkle --art-sheet out.png`.

## Controls
Settings window: random quote/image checkbox, instruction-line checkbox, "Send test notification". CLI: `python -m sparkle --test-notification`. Config keys: `random_notifications`, `show_instruction`. If anything fails the old fixed message is sent, so a reminder is never lost.
