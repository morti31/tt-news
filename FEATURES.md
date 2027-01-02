# Features: one a day

The site calls this section **Analysis** (nav, section heading, labels). The URL stays /features/ and the data category stays "Features".

A daily scheduled run writes one feature (analysis, opinion or original data), at least 1,000 words, and publishes it straight to `main`. There is no approval step, so every fact, name, number and quote must be checked against its source before committing. Tom is told by push notification and asks for changes afterwards if he wants them.

## Each run

1. Pull `main`.
2. Pick the topic. **Timeliness comes first: every feature should feel like it belongs to this week in table tennis.** Before choosing, check what is happening now and in the next week or so: the WTT events and championships on the calendar (`data/schedule.json`, `data/events.json`), the latest stories on the site (`data/news.json`, recent files in `data/articles`), the club season (the TTBL, Champions League, Pro A, T.League, Super League and UTT tables and fixtures in `data/clubs`), the newest world ranking and any big moves in it, and the week's news on the web (results, injuries, transfers, retirements, rule changes, anniversaries). Then:
   - A topic requested by Tom still comes first.
   - An **Up next** item marked "date-pinned" runs on its date and takes priority over everything else that day; before then it is skipped.
   - Otherwise take the backlog idea that best connects to what is happening now (for example, a feature on club economics while the Bundesliga and Champions League are in full swing, a serve-rules piece during a major where a serve was faulted, a history of an event in the week it is played). Use the news as the way in: open on this week's moment where possible and say in the first three or four paragraphs why the subject matters now.
   - If nothing in the backlog fits, write a new topic drawn from the news (add it to **Done** with a tag as usual), provided it can be researched to the same standard.
   - Use the audience mix (below) to break ties between equally timely ideas: look at the audience tags on the last six items under **Done** and prefer the audience least represented there. Only when nothing is especially timely, take the first item under **Up next** whose audience is the least represented. Write whichever topic you choose for the audience that suits it.
   - When fewer than four ideas are left, add five new ones to the end of **Up next**, tagged so that the backlog stays about a third each, and favour ideas tied to events coming up in the next month (note the event and its dates in the item).
3. Research, write, build the data and make the cover (below).
4. Move the topic to **Done** with the date and slug, commit everything to `main` and push. Then send Tom a push notification: "Today's feature is live: <headline> <link>", using the clean link `https://eleventabletennis.com/news/<slug>`.

## Audience: a third each

Features aim at three audiences in equal measure over any run of nine, so that every kind of reader is covered. Tag every backlog and Done item `[New]`, `[Both]` or `[Expert]`.

- **[New]: newer fans** (about a third). Assume the reader has watched a Lebrun or Sun Yingsha highlight and wants to know more. Explain every term, rule and name the first time, with no jargon left undefined, and make the reader feel the sport's depth rather than talked down to.
- **[Both]: new and established fans** (about a third). A subject with a way in for the newcomer and a sharper angle, a surprise or new data for the long-time follower: money, the calendar, a player or a family, a place.
- **[Expert]: established, expert fans** (about a third). Assume knowledge of the rankings, the circuit, equipment and the history of the game. Go further and into detail: tactics, rules and their enforcement, governance, finance, technique, with original data and named sources. Don't stop to explain what an expert already knows, but never be impenetrable.

## Voice and history

- **Write like the Guardian's long reads and the New Yorker**: intelligent, precise, sophisticated prose with a distinct point of view, wit used sparingly and never at the expense of accuracy. Build paragraphs that carry an argument; vary rhythm and sentence length; prefer the telling detail, the scene and the well-chosen quote to summary. Use a metaphor only when it clarifies. Respect the reader's intelligence at every level of expertise. Style rules in STYLE.md still apply (no clichés, no em dashes, no "not X but Y").
- **Always bring in historical context, and plenty of it.** Every feature places its subject in the sport's history: how it began, who changed it, which rule, match, player or decision made today possible, with dates and names. Aim for history to run through at least a quarter to a third of the piece, woven into the argument and not parked in a single "background" paragraph: the 1926 founding of the ITTF and the first World Championships in London in 1926, the Japanese sponge revolution of the 1950s, "ping-pong diplomacy" in 1971, the switch to the 40mm plastic ball in 2014 and the move to 11-point games in 2001 are examples of the kind of turning point to look for. Verify every date, name and figure against a reliable source (the ITTF's own history, the museum, books, newspaper archives, federation records), say where a disputed account differs, and never repeat a legend as fact.
- **Don't settle for "no explanation found".** Before writing that something is unexplained or couldn't be confirmed, search further: the ITTF's and WTT's own statements (ittf.com news and press releases), then secondary sources (Reuters, AP, national news agencies, and reporting in the relevant language, such as Russian, Chinese, Japanese, German or French outlets) when the primary source can't be reached. Use what you find, attributed to its source, and say "could not be confirmed" only after both have been tried.
- Newer-fan pieces explain the history as a story; expert pieces use it to test a claim or a trend against the record, with figures from earlier decades where they exist.

## How to write it

Follow STYLE.md (Guardian style) throughout; its Features section is the model. In particular:


- **Open on a person and a moment** (recent where the subject has one, or a defining moment from the sport's history): a result, a quote, a decision, told as a scene. Widen out to the bigger story by the third or fourth paragraph.
- **Two headlines: an evergreen `title` and a newsy `top_title`.** The `title` is the feature's permanent headline, used on the article page, the Analysis section, search results, the feed and everywhere else, and it must still read well in a year ("The serve, explained: why table tennis's first shot has the strictest rule"). When the piece is built on something newsworthy (a result, a controversy, a retirement, a transfer, a rule change or a decision in the past fortnight, or an event being played this week), also add `top_title`: the same piece headlined on the news, which the build shows only where the feature appears in Top stories, on the home page and in article sidebars. It names the hook concretely first (the event, player or decision) and then asks or answers the bigger question: "After last week's service-fault row in Istanbul, what makes a table tennis serve legal?" (patterns: "After <this week's news>, <the bigger question>?", "As <event> begins, <what it shows>"). Keep it under 90 characters and follow the headline rules in STYLE.md. A feature with no news hook has no `top_title`. The slug and `seo_title` stay evergreen (no "last week", no dates).
- **Subheadings**: break the piece into sections with `## ` subheadings in `body`, around three in a feature (a long piece can take one more, a short one one fewer), never before the opening paragraphs. Keep them short and plain, a few words that say what the section covers ("How the calendar grew", "Why the men stopped chopping"), not puns or questions strung together.
- **Explain the system behind it**: history first, then money, rules, who decides. Clear explanation built around people rather than lists of numbers. Define jargon for [New] and [Both] pieces; [Expert] pieces may use the sport's own terms.
- **Carry it with quotes**: secondary sources are fine. Quote only words that appear exactly in the published source, and say where they come from in the sentence: "Lebrun told L'Équipe", "Sun Yingsha said in an interview with Xinhua". Don't attribute results or other established facts to an outlet; put those sources in `sources` only. Player and coach quotes can run to two or three sentences (up to about 40 words); use as many voices as the story needs, and don't quote an outlet's own prose. Never invent or tidy a quote. Name translated quotes as translated: "told Sohu (translated from Chinese)". Print only the English translation, never the original Hungarian, French, German or other words alongside it.
- **Check the match database before counting.** Before using `data/matches` for any count, list the events the count covers in `data/matches/events.json` and check that each has matches (`n` above 0). An event marked `"skip": true` or with `n` 0 that should be there (a real senior event, not a TEST or SIM copy) has been missed by the sync: load it with the Match sync workflow (`gh api repos/morti31/tt-news/actions/workflows/match-sync.yml/dispatches -X POST -f ref=main -f "inputs[backfill]=<id> <id>"`), wait for the run, pull, and then count. If it still won't load, leave it out and say so in the chart note.
- **Bring original data together**: every piece has at least one number Eleven worked out itself (a count, a share, an average, a comparison over time), shown in a chart, with the method in one sentence. Keep to two or three numbers per paragraph; lists of names and countries go in the chart.
- **Atmosphere and tension.** Features set the scene and let the stakes build: the score as the clock, the hall and the crowd where a report or broadcast describes them, the pause before the decisive point, the player's face and body language where video or photographs show it (watch the clip before describing it). Use physical verbs, present-tense scene-setting in the opening, and let a paragraph hold its result until the last line when the story is a comeback. The limit is the same as everywhere: dramatise what is on the record and never state an invented thought, noise or gesture as fact. See STYLE.md, "News with a feature writer's eye".
- **Pieces about several matches** ("five matches worth rewatching", head-to-heads, lookbacks built on a set of matches): give each match its own `## ` section, headed "Player A v Player B, City Year" (for example "Wang Chuqin v Ma Long, Xinxiang 2022"), with the intro, history and data before the first section. Under each section embed the full match, or the official highlights when no full match exists, with the body item `{{video:<YouTube id>|Full match: Player A v Player B, round, event year|World Table Tennis}}`. Find the video on World Table Tennis's channel (`https://www.youtube.com/@wttglobal/search?query=<players>+<event>` through the probe workflow), then the ITTF's or a broadcast partner's, and confirm the title and channel with `https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=<id>&format=json` (also through the probe) before adding it. Never use fan uploads.
- **End on an image, a quote or a sharp line** that answers or reframes the opening. Never a promise of future coverage.
- **WTT and the ITTF (for now)**: Eleven relies on WTT's data, so features about WTT or the ITTF stay informational. Same depth, data and history as any other feature, but no verdicts on their business or governance, no "breaking", "blame" or "has failed" framing, and no allegations or speculation about named individuals, ownership or investigations. Report what the published figures, rules and official statements say, give WTT's or the ITTF's own position where one exists, and let readers draw conclusions. Use `"kind": "Analysis"` or `"Feature"` for these, not `"Opinion"`. Player and federation views can be quoted, attributed and balanced.
- Separate fact, reported claims, allegations and opinion clearly. Opinion pieces say they are opinion (`"kind": "Opinion"`) and still get every fact right.
- British English. At least 1,000 words, and longer when the story needs it: a history or a big subject can run to 2,000 words or more. Length must come from reporting, quotes and data, never padding. No em dashes, no clichés ("game-changer", "testament to", "landscape", "delve"), no "not X but Y", no padding.
- Byline: no `"author"` field and no personal names anywhere on the site. Every story, article, feature and guide is credited to the Eleven Team by the build, and the About, Contact and article pages name no individual. Never write the names of Tom, Michael or Michelle in published copy.

## SEO

- `slug`: 3 to 7 keyword words, lowercase, hyphens, no dates unless needed (e.g. `chinese-born-players-world-top-100`).
- `title`: the headline (under 90 characters), written for readers.
- `seo_title`: under 60 characters, the phrase people search, main keyword first (e.g. "Chinese-born players in table tennis's world top 100").
- `description`: 140 to 155 characters, says what the reader learns, includes the main keyword.
- `standfirst`: one or two sentences, different from the description.
- Main keyword in the first paragraph; related terms (player names, event names in full) used naturally.
- Two to four internal links in the body with `[words](/path)`: event pages (`/events/<id>.html`), `/rankings.html`, earlier stories (`/news/<slug>.html`). One or two outbound links to the primary sources.
- Every source in `sources`.

## File format

`data/articles/<slug>.json`:

```json
{
  "slug": "...", "category": "Features", "section": "previews | talking-points | lookbacks | season | data | long-reads | opinion", "kind": "Analysis | Opinion",
  "date": "YYYY-MM-DD", "published": "YYYY-MM-DDTHH:MM:00Z",
  "title": "...", "top_title": "... (only with a news hook)", "seo_title": "...", "description": "...", "standfirst": "...",
  "body": ["paragraph", "paragraph with an [internal link](/rankings.html)", "..."],
  "charts": [{"after": 3, "title": "...", "rows": [["label", 12], ["label", 9]], "unit": "%", "note": "How Eleven counted", "source": "[Source](https://...)"}],
  "cover": {"stat": "1 in 4", "label": "short line under the number", "colour": "#3a66e0"},
  "sources": [{"name": "...", "url": "https://..."}]
}
```

Then `python3 tools/feature_cover.py <slug>` (writes `img/features/<slug>.jpg`) and `python3 tools/build_site.py` to check it builds. Commit the article, the cover and this file to `main` with a message like "Feature: <headline>" and push. If the push is rejected because `main` has moved on, run `git pull --rebase origin main` and push again.

## Getting WTT data

The scheduled runs can't reach WTT directly. Use the probe workflow, which runs on GitHub's servers and saves the replies to the `probe` branch:

```
gh api repos/morti31/tt-news/actions/workflows/wtt-probe.yml/dispatches -X POST -f ref=main -f "inputs[paths]=<path or full URL> <path or full URL>"
# wait for the run to finish, then:
git fetch origin probe && git show origin/probe:1.body
```

Paths are under `https://wtt-website-api-vm-frontdoor-hhaec5epbhdyfugz.a01.azurefd.net/liveeventsapi/api/cms/` (for example `GetEventSchedule/<id>` has players' birth dates; `GetOfficialResult?EventId=<id>&include_match_card=true&take=100` has every result). The ranking is in `data/rankings.json`.

## Analysis sections

Every piece sets `"section"`, which places it on the Analysis page (`/features/`):
- `previews`: form guides and ones to watch, published two to five days before a Grand Smash, WTT Champions, WTT Finals, World Cup or World Championships. Build them on Eleven's own data (WTT race and world ranking points, results this season, head-to-heads from the site) and name men and women in equal number.
- `talking-points`: four to six things we learned, published within two days of a Grand Smash, Champions, Finals, World Cup or Worlds ending, with the numbers behind each.
- `lookbacks`: history timed to an event on the calendar (past finals, champions, memorable matches at the event or venue), published in the week or two before it.
- `season`: the year in numbers, Eleven's players and match of the year, the season ahead.
- `data`: original-number pieces (workloads, ages, money, rankings).
- `long-reads`: everything else; `opinion`: opinion pieces (`"kind": "Opinion"`).
These calendar pieces take priority over the general list on their dates: when a date-pinned item below is due, run it that day. Talking points and previews count as the day's feature. After each event, add the next year's equivalents for the same event to the list if they are not there.

## Up next

Date-pinned calendar pieces (run on or near the date given):
- [Expert] (talking-points) Tactics room: one WTT Finals final broken down rally by rally from Eleven's point-by-point data (publish 16 December)
- [Both] (season) The rise of 2026: dropped (30 December 2026); the breakthrough players are covered in the players of the year piece and 2026 in numbers.
- [New] (season) Under-19s to watch in 2027 (publish about 31 January 2027, after the Tactics series)
- [Both] (lookbacks) The WTT Champions series since 2021: who has won it and who keeps missing out (publish 15 January 2027, before Champions Shanghai)
- [Both] (previews) WTT Champions Shanghai: ones to watch (publish 17 January 2027)
- [Both] (talking-points) WTT Champions Shanghai: what we learned (publish 25 January 2027)
- [Both] (lookbacks) Every Singapore Smash champion, the upsets, and how the Grand Smash tier came about (publish about 13 February 2027)
- [Both] (previews) Singapore Smash: ones to watch and form guide (publish about 16 February 2027)
- [Both] (talking-points) Singapore Smash: what we learned (after it ends)
- [Both] (previews) WTT Champions Chongqing: ones to watch (publish about 7 March 2027)
- [Both] (talking-points) WTT Champions Chongqing: what we learned (after it ends)
- [Both] (lookbacks) The World Cup since 1980, and France hosting it in the Lebrun era (publish about 24 March 2027)
- [Both] (previews) World Cup Montpellier: ones to watch (publish about 27 March 2027)
- [Both] (talking-points) World Cup Montpellier: what we learned (after it ends)
- [Both] (lookbacks) World Championships series, part one: the trophies, from the St Bride Vase and the Corbillon Cup to the Iran Cup (publish about 1 May 2027)
- [Both] (lookbacks) World Championships series, part two: the greatest Worlds finals (publish about 8 May 2027)
- [Expert] (lookbacks) World Championships series, part three: the countries that won world titles outside China, with Eleven's count by decade (publish about 15 May 2027)
- [Both] (previews) World Championships Astana: ones to watch and form guide, men and women (publish about 19 May 2027)
- [Both] (talking-points) World Championships Astana: what we learned (after it ends)
- [Both] (previews) WTT Finals Hong Kong 2027: ones to watch, men, women and mixed (publish two to five days before the 2027 Finals)
- [Both] (talking-points) WTT Finals Hong Kong 2027: what we learned (within two days of the 2027 Finals ending)

Recurring formats (use when no calendar piece is due, and after events):
- [Expert] (talking-points) Tactics room: one big match broken down from the point-by-point data, after any Grand Smash or Champions final worth it
- [Both] (previews) Head-to-head: the deep record of one rivalry, when the two are drawn to meet or meet in a final
- [Both] (lookbacks) On this day: short lookbacks on the anniversary of a famous final (check `data/events.json` and history for anniversaries in the coming week)

Series on the back burner (Tom, 7 December 2026). Not scheduled and not for the daily run to pick up until Tom says so (Tactics is now scheduled; see below). When one is started, it runs as a block: every instalment on consecutive days, a short time apart (the "Series" rule at the foot of this section), never spread across fallow weeks. Name them "<Series>, part N: ..." and add `"series"` to the file; link the previous and next instalment. Each instalment needs original Eleven data where possible and the history rule above.

*Tactics series: how the game is played.* SCHEDULED (Tom, 30 December 2026), in order, on the daily feature run's one-every-other-day rhythm: part 1 on 5 January 2027, part 2 on 7 January, part 3 on 9 January, part 4 on 11 January, part 5 on 13 January, then a break for WTT Champions Shanghai (lookback 15 January, preview 17 January), part 6 on 19 January, part 7 on 21 January, part 8 on 23 January, Champions Shanghai talking points on 25 January, part 9 on 27 January, part 10 on 29 January. On those dates the part comes before any other backlog topic. Ten parts, [New] and [Both] early, [Expert] later:
1. [New] The rally in four shots: serve, receive, third ball, then everything after (what each does, who has the advantage and why the first four shots decide most points; use Eleven's point-by-point data for the share of points ended by shot four)
2. [New] The serve: spin, deception, the 2002 hidden-serve ban and the rules an umpire checks
3. [New] Receiving: short, long, flick and push, and why the banana flip changed the game
4. [Both] Topspin, backspin and sidespin: what the ball does and how a bat's rubber makes it
5. [Both] Attackers, defenders and all-rounders: the playing styles, from the choppers to Ma Long
6. [Both] Footwork: why the best players are rarely out of position, and how China trains it
7. [Both] Forehand against backhand: where points are won and lost, with data from Eleven's results by wing
8. [Expert] Playing the left-hander, the penholder and the chopper: matchups and the coaching behind them
9. [Expert] Timeouts, the towel rule and in-match coaching: what changes in a final game
10. [Expert] Doubles tactics and the mixed team: partnering, serving order and the Mixed Team World Cup rules

*Top 100 players of all time: two series, one for the men and one for the women.* ON HOLD (Tom, 30 December 2026): not before February 2027, and not started until Tom confirms in chat; a reminder goes to him in late January. Daily and scheduled runs must not start it. Each is a separate ten-instalment countdown in tens (100 to 91, then 90 to 81 and so on to the top ten, which gets two parts), [Both] throughout, men's and women's published as two blocks, not interleaved. Part one of each opens with a "How we ranked them" section naming the criteria (world titles, Olympic medals, years at number one, team titles, era-adjusted dominance, longevity), the sources (ITTF records, Wikipedia lists as a starting point checked against the ITTF and federation pages) and the data Eleven holds. Each entry is a few sentences naming titles with years. Never invent a ranking position or title count: verify every title against the competition pages on Eleven (/competitions/) and the ITTF, and say so where a source disagrees. End each series with the full list on one page, linking the winners tables on the competition pages from each entry. Say where ranking living players in the top ten is a close call.

General list:

1. [Both] Equal billing? (opinion with data: share of coverage given to men's and women's events at the last three majors)
2. [Both] Why has table tennis been a niche sport forever? (feature: how the sport was built in the 1920s and 1930s, the Asian centre of gravity, Olympic inclusion in 1988 and why that did not make it mainstream in the West; history from the ITTF's own records and books on the sport's past)
3. [New] Penhold or shakehand? (feature: how the two grips developed in China, Japan and Europe, who still uses penhold, with a count of grips in the world top 100)
7. [New] Doubles explained: why partners alternate shots, why left-right pairs are prized and how the Olympic doubles changed (before the Singapore Smash, February 2027)

## Done

- 2026-10-27: Exported talent: how many of the world's top 100 learned the game in China? (`chinese-born-players-world-top-100`) [Both]
- 2026-10-28: Why the men's world top 10 has got four years younger while the women's has aged (`average-age-table-tennis-world-top-10`) [Both]
- 2026-10-29: Japan's choppers keep an old art alive as defence disappears from the men's game (`table-tennis-choppers-defenders-history`) [Both]
- 2026-11-01: WTT's money, part one: China's money, and where it actually goes (`wtt-china-money-table-tennis-part-one`) [Both]
- 2026-11-02: WTT's money, part two: where it comes from, and what the 2025 accounts show (`wtt-finances-ittf-accounts-part-two`) [Expert]
- 2026-11-03: Why no two table tennis tables play alike (`table-tennis-tables-speed-bounce-suppliers`) [New]
- 2026-11-05: How much do the top players play? Eleven counted every WTT match since June (`wtt-calendar-player-workload-injuries`) [Expert]
- 2026-11-07: The Lebrun effect: has one family changed French table tennis? (`lebrun-effect-french-table-tennis-licences`) [New]
- 2026-11-09: Where table tennis prize money goes, from Bergmann's Wembley to WTT (`table-tennis-prize-money-where-it-goes`) [Both]
- 2026-11-10: Boosting: how table tennis's open secret outlived the speed glue ban (`table-tennis-boosting-speed-glue-racket-control`) [New]
- 2026-11-11: English table tennis still runs on leagues built in the 1930s, and it shows (`english-table-tennis-leagues-clubs-membership`) [Both]
- 2026-11-13: Hungary is scrapping TAO, the sport subsidy table tennis was never allowed to share (`hungary-table-tennis-funding-tao-reform`) [Expert]
- 2026-11-15: Why the world's best table tennis players still play in Germany's Bundesliga (`why-best-table-tennis-players-play-in-germany-bundesliga`) [Expert]
- 2026-11-17: The serve, explained: why table tennis's first shot has the strictest rule (`table-tennis-serve-rules-explained`) [New]
- 2026-11-24: Russia's road back to table tennis, from the 2022 ban to Chengdu (`russia-return-table-tennis-ittf-ban`) [Both] (requested by Tom)
- 2026-11-29: Mixed team table tennis, explained: the format that puts men and women on one scoreboard (`mixed-team-table-tennis-format-explained`) [New] (new topic, tied to the Mixed Team World Cup in Chengdu; published in the catch-up after the 07:21 run missed on the usage limit)
- 2026-12-01: Thirty years of table tennis's season finale, and why it lets outsiders in (`table-tennis-season-finale-wtt-finals-history`) [Both] (new topic, tied to WTT Finals Hong Kong, 9 to 13 December)
- 2026-12-03: Fan Zhendong left the world stage at his peak. China's men have not been the same since (`fan-zhendong-career-china-mens-dominance`) [Both] (backlog item, tied to the Mixed Team World Cup and WTT Finals Hong Kong and Fan's first Bundesliga defeat)
- 2026-12-05: WTT Finals Hong Kong men's preview: why the 13th man in the race is the one to avoid (`wtt-finals-hong-kong-2026-mens-preview-form-guide`) [Both] (date-pinned preview)
- 2026-12-07: Eight players, no defeats: how China made mixed team table tennis their own (`china-mixed-team-world-cup-dominance`) [Both] (date-pinned; requested by Tom)
- 2026-12-09: WTT Finals Hong Kong women's and mixed preview: Sun Yingsha's 17-1, and the rest chasing her (`wtt-finals-hong-kong-2026-womens-mixed-doubles-preview`) [Both] (date-pinned preview; published after the first morning session, so it takes in Calderano and Takahashi's win over the defending mixed champions)
- 2026-12-11: Five WTT Finals matches worth rewatching, from Xinxiang to Hong Kong (`wtt-finals-classic-matches-worth-rewatching`) [Both] (date-pinned lookback; opens on Hayata's win over Wang Manyu in Hong Kong that morning)
- 2026-12-13: How a gas company built Europe's best table tennis club in Orenburg (`fakel-gazprom-orenburg-russian-table-tennis-club`) [Expert] (backlog item, opens on Liang Jingkun's Fakel debut in Verkhnyaya Pyshma on 12 December, the day before EU ministers meet on the ban on Russian teams)
- 2026-12-15: WTT Finals Hong Kong 2026: what we learned from the tightest season finale yet (`wtt-finals-hong-kong-2026-talking-points`) [Both] (date-pinned talking points)
- 2026-12-20: How China picks its table tennis team, from the 1952 nationals to today's formulas (`how-china-picks-table-tennis-team-selection`) [Expert] (backlog item, opens on Zhejiang's first men's team title at the National Championships in Fuzhou; taken instead of the date-pinned "rise of 2026" piece, which was skipped because the start-of-2026 world ranking list could not be retrieved to verify who broke into the top 50)
- 2026-12-22: The most watched table tennis of 2026, from CCTV's millions to YouTube's clips (`most-watched-table-tennis-2026`) [Both] (requested by Tom; date-pinned for 23 December but run a day early because the one-every-other-day rule blocks the 23rd; YouTube counts read 22 December from the WTT and ITTF channels' searches; no published 2026 TV figures found for Japan, Germany, the UK, Brazil or India)
- 2026-12-24: Marty Supreme, one year on: what a Hollywood film did for table tennis (`marty-supreme-effect-table-tennis`) [Both] (requested by Tom; date-pinned for 25 December but run a day early because the one-every-other-day rule blocks the 25th after this run; Wikipedia page views read 24 December from the Wikimedia API; no 2026 membership totals yet published by USA Table Tennis or Table Tennis England, and the DTTB's latest count predates the German release)
- 2026-12-26: How the table tennis world ranking works, and why an Olympic champion can be left off it (`table-tennis-world-ranking-explained`) [New] (backlog item, opens on Matsushima's rise to No 1 and the year-end list, tied to WTT Champions Shanghai and Japan's All Japan clash; points tables and shares read from the week 52 ranking breakdowns of 21 December; the ITTF's ranking regulation PDFs could not be fetched, so rules are taken from ITTF and ETTU announcements and the breakdown data)
- 2026-12-28: Eleven's players of the year 2026: Sun Yingsha, Sora Matsushima and the matches that made the season (`table-tennis-players-of-the-year-2026`) [Both] (date-pinned season piece; breakthroughs Miwa Harimoto and Wen Ruibo, matches of the year the Macao World Cup men's final and the London world team women's final; records counted from WTT and ITTF events, Olympic Games, Asian Games and continental events left out)
- 2026-12-30: From Ogimura to Matsushima: how Japan became China's closest table tennis rival (`japan-table-tennis-rise-elite-academy-t-league`) [Expert] (backlog item, opens on Japan's stars missing the All Japan Championships for WTT Champions Shanghai; year-by-year top-50 counts replaced by Eleven's count of Japanese individual World Championships medals per championships by decade, from the Wikipedia medallists list, because past ranking lists could not be retrieved; top-100 counts from the 28 December ranking)
- 2027-01-01: 2026 in numbers: Japan's 38 titles, China's thinner top and the players who never stopped (`table-tennis-2026-in-numbers`) [Both] (date-pinned New Year's Day season piece, requested by Tom; singles titles by country counted over all 55 WTT and ITTF individual events, with the Astana Star Contender men's final added from reports because the results feed lacks it; top-tier comparison with 2025 over the 24 titles at the Champions, Grand Smash, World Cup and Finals events; ranking climbers measured from the 16 December 2025 list as recorded on Wikipedia, with Sato's start from Spread's 30 December 2025 list, because the full start-of-year list could not be retrieved; matches counted in all disciplines without walkovers)
- 2027-01-02: Ten storylines for 2027: Matsushima's defence, Sun's reign and the Worlds in Astana (`table-tennis-2027-ten-storylines`) [Both] (date-pinned season piece, run a day early at Tom's request on 2 January because news was light, overriding the one-every-other-day rule; also made the lead story, pinned to 12:00 UTC on 3 January in UPDATE.md; original data is the share of each top-10 player's counted ranking points that expire before the Astana Worlds open on 22 May, from the week 53 ranking breakdowns)


Series: when a feature runs in parts, name them "<Series>, part one: ..." and "<Series>, part two: ...", link each part to the other in the first paragraph, and publish the parts on consecutive days.

## Where analysis pieces appear

Every Analysis piece also appears in the "Go deeper" sections (picture card beside the matching guides) on the pages it relates to, chosen by `tools/explainers.py` in this order:

1. **Its `related` field**, which every new piece must have, in `data/articles/<slug>.json`:
   `"related": {"players": ["Félix Lebrun", "Alexis Lebrun"], "events": ["WTT Champions", "World Championships"], "leagues": ["bundesliga"], "pages": ["rankings", "events", "clubs", "players"]}`
   - `players`: profile names exactly as on the site; the piece shows on those profiles.
   - `events`: words of an event's name or series; the piece shows on every event page that matches, now and in future years ("WTT Champions" covers every Champions event).
   - `leagues`: league page slugs (bundesliga, super-league, t-league, pro-a, champions-league, mltt, utt).
   - `pages`: index pages (rankings, events for Tournaments, clubs); "players" adds it, at low priority, to every profile.
   List the players, events and leagues the piece is really about, not every name it mentions.
2. Tags it shares with the page's subject.
3. The subject's name in its title or standfirst.

Every piece needs a cover image. News stories show the Analysis piece that shares the most tags with them.


To-do list (Tom, 31 December 2026): https://claude.ai/artifact/MyQvMcBEY6hrhqbw2U4UuS (a Claude Docs doc, id a9d72a5d-c714-4d18-a754-128a47435df5). When a run finishes something on it, tick it off with the Claude Docs tools; when a run finds new work that needs Tom or a later session, add it under "For Tom" or "For Claude".
