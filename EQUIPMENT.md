# The equipment hub

Built 22 and 23 December 2026 at Tom's request: a Rotten Tomatoes-style section for blades and rubbers. Pages are
written by `tools/build_equipment.py` on every build: `/equipment/` (the hub, with filters), `/equipment/<slug>.html`
(one product) and `/equipment/pros.html` (What the pros use). Player profiles link each blade and rubber to its page.

## What makes it different (and what search should find)

Only Eleven puts three things together: a critics' score worked out from published reviews, a speed, spin and control
profile from what those reviews say, and the confirmed setups of the world top 100 women and men. Titles, descriptions
and links lead with those: "<maker> <product>: which pros use it, speed, spin and reviews" (with the score once there
is one), "<player>'s bat" on profiles (linked to /equipment/pros.html#<player slug>), and "What the pros use".

## Data

- **Products**: `data/equipment/products/<slug>.json`, format in the docstring of `tools/build_equipment.py`. The slug
  is maker plus name (`butterfly-dignics-09c`). Specs and maker figures come only from the maker's own page; never
  copy a maker's descriptions or photos. `aliases` are other spellings used in setups.
- **Setups**: each player's `equipment` in `data/players/<slug>.json`: `blade`, `forehand`, `backhand` (or `other`
  when the side isn't known), `sponsor`, `confirmed` (the source's own date, or the day Eleven checked an undated
  source), `source`, and `<slot>_source` for a slot taken from a different source. Source order: the maker's
  sponsorship page (Butterfly: `tools/equipment_butterfly.py`, using the bio's `"butterfly"` page slug; lists blade,
  forehand, backhand in that order), the player's club or the player, then Table Tennis Reference
  (tabletennis-reference.com/player/detail/<id>, labelled sides, undated) or a named news report. Wikipedia and shops
  are last resorts. Never guess a side or a product. `tools/equipment_names.py` tidies names written in capitals.
- A setup string links to a product page when it matches the product's name or an alias (maker names and brackets are
  ignored). Unmatched products are listed as text until a product file exists: add one when a product is used by
  two or more top-100 players, after confirming the maker.

## Reviews and the scores

- **Critics** are published reviews by independent reviewers: review sites, blogs, coaches and YouTube channels.
  Not counted (`"independent": false`, listed but left out of the score): shops and distributors (Megaspin,
  Tabletennis11, Butterfly's own sites such as butterflyonline.com), sponsored players and anyone paid by the maker.
  Not collected at all: user-review databases and forum votes (Revspin, the TableTennisDaily product ratings, Table
  Tennis Reference reviews); those are other sites' audience scores, and copying them breaches their terms. A
  substantial forum review written by a known reviewer may count; a forum thread doesn't.
- **TableTennisDaily staff reviews** (Dan Ives, listed at tabletennisdaily.com/equipment/authors/dan.1/reviews) count:
  the star rating and pros are his verdict, his own /10 scores are the attributes (not the page's user averages).
  Skip unboxings. Members' reviews on the same pages are user reviews and are not collected.
- **Table Tennis Spot** (tabletennisspot.com) is left out: it reuses maker copy and earns from a shop.
- **Verdict**: positive or negative, from the review's own bottom line. A review that says most people should avoid
  the product is negative even if it praises it for top players.
- **Quote**: one exact line under 15 words, always with the link. Never more.
- **Reviews in other languages** (Tom, 30 December 2026; this replaces any older instruction, including in the weekly task, to quote English reviews only): search in Japanese, Chinese, Korean, German, French, Spanish, Russian and other languages too, and count independent reviews in any language. Give each one a quote: Eleven's own faithful English translation of one line, under 15 words, with `"quote_lang": "<language>"`; the page shows it as "(translated from <language>)". Never paraphrase into a claim the reviewer did not make.
- **The maker's word** (`"maker_says"`): one exact line under 15 words from the maker's own product page (`maker_url`), shown under "From the maker and shops" with shop, distributor and sponsored reviews. None of these count towards the score.
- **In plain English** (`"plain"`: {"short", "more"}; Tom, 30 December 2026): every product has a plain-language description a newcomer can follow, shown prominently under the product name and, short version with "Read more", on the hub cards. `short` is one sentence of about 20 words: what it is and who it suits. `more` is two to four sentences: what the reviews say it is like (speed, spin, control, feel), what the construction means in practice, and any catch. Build it only from the counted reviews, the maker's page and the specs; never claim what no source says, never use jargon without explaining it, British English, no em dashes. Rewrite it when new reviews change the picture, and write one for every new product.
- **Revspin (permission granted 31 December 2026 by Arthur Lui, Revspin)**: Revspin's overall rating and number of ratings are shown on each product page and COUNT in the players' score. Terms: read at most once a week (the Monday equipment run, never more often); credit Revspin and link to the product's Revspin page; never add rel="nofollow" to Revspin links; show the Revspin logo beside the text name, served from Eleven (img/partners/revspin-logo-on-dark-216.png), never hotlinked. Figures come from the product's Revspin page: "Overall" (out of 10) and "User Ratings (N)". Never copy Revspin's user reviews or comments. TableTennisDaily and Tabletennis Reference stay shown but not counted until they give permission.
- **Players' ratings from other sites** (30 December 2026). Shown now, at Tom's decision: each site's overall rating and number of ratings appear on the product page's "Players' ratings on other sites" cards (sites with `"show": true`; Revspin gave written permission on 31 December 2026, see below), credited and linked, refreshed weekly by the equipment task from the product's page on each site (Revspin "Overall" and "User Ratings"; Tabletennis Reference "Rating"/"Evaluation" and review count; TableTennisDaily stars and ratings). Never copy members' reviews or comments. Counting them in the players' score is still switched off: `data/equipment/external-ratings.json` lists each site and whether it has given written permission. Revspin was asked by email on 30 December 2026; TableTennisDaily and Tabletennis Reference have contact forms only and had not been asked yet. When a site says yes, set its `"allowed": true` with `"granted"` and `"terms"`, then record each product's overall rating, scale, number of ratings and read date under `"ratings"` and refresh them weekly, as the terms allow. The players' score then combines them with Eleven's readers' ratings, weighted by number of ratings (the site's overall turned into a score out of 100; each reader counts 100 for recommend, 0 for not), and names each source and its count. Never record or show figures from a site that has not said yes.
- **Players' ratings elsewhere** (`"elsewhere"`: list of {site, lang, url}): links to the product's page on Revspin, TableTennisDaily and Tabletennis Reference (Japanese), shown as link cards. Link only: never copy their scores, counts or user reviews onto Eleven (their databases, their terms). Check each link opens the right product before adding it.
- **YouTube reviews** count like written ones, but only once the video has been watched or its transcript read: a verdict is never taken from a title, thumbnail or description. YouTube blocks transcripts and pages from the cloud, so these need a browser session; skip them in runs without one. Channels tied to a shop or sponsored by the maker (TableTennis Addict, ThanksTableTennis, TT4U, Looeelooee for Butterfly) are listed as not counted.
- **Ratings**: 1 to 5 for each attribute the review addresses (rubbers: speed, spin, control, hardness, throw, weight,
  durability; blades: speed, control, stiffness, feel, weight). A review's own number converts by halving a /10 score
  (round half up); words convert as very low 1, low 2, medium 3, high 4, very high 5. Leave out what it doesn't say.
- The critics' score shows from 3 counted reviews and an attribute from 2 (Tom, 23 December 2026); each figure states how many reviews it rests on. A product page is indexed by
  search once it has a score or 3 top-100 users; until then it carries noindex.

## Keeping it up to date

- **Weekly (Mondays)**: the "Eleven equipment hub" scheduled task (Claude usage) adds
  reviews (most-used products first), confirms missing top-100 setups, fills product specs and maker pages, and adds
  products that reach two top-100 users.
- **Monthly**: re-confirm about a quarter of the top-100 setups, oldest first; re-run `python3 tools/equipment_butterfly.py`.
- **News runs**: a reported kit switch or sponsor change updates the player's `equipment` (UPDATE.md knock-on changes).
- **Phase 2** (built 24 December 2026):
  - **Players' score**: readers who have played with a product say whether they'd recommend it and may rate speed, spin and control 1 to 5 (`ratings.js`, a Durable Object; numbers only, one rating per product per reader, 30 a day per address). It shows from 5 ratings, apart from the critics' score, on product pages, hub cards, the compare tool and the bat builder. Never add, edit or seed ratings by hand.
  - **Compare** (`/equipment/compare.html?p=a,b,c`) and **Bat builder** (`/equipment/bat-builder.html?b=&f=&k=`): built from `/equipment/data.json`, the script is `eqtools.js`. The builder shows each part as the reviews describe it and which top-100 players share the parts; it never adds the parts up into one number.
  - **Equipment in the news**: stories naming a product ("<maker> <name>", or a name with a model word or digit) are listed on its page and on the hub, automatically.
  - **Club products**: 14 popular Butterfly products added (Rozena, Glayzer, Tenergy 80 and 25, Sriver, Sriver EL, Roundell, Primorac, Primorac Carbon, Petr Korbel, SK7 Classic, SK Carbon, Timo Boll Spirit, Innerforce Layer ALC.S). Add others that readers ask about or that club players widely use, with the maker's figures.
- **Phase 3** (not built): where to buy.


To-do list (Tom, 31 December 2026): https://claude.ai/artifact/MyQvMcBEY6hrhqbw2U4UuS (a Claude Docs doc, id a9d72a5d-c714-4d18-a754-128a47435df5). When a run finishes something on it, tick it off with the Claude Docs tools; when a run finds new work that needs Tom or a later session, add it under "For Tom" or "For Claude".
