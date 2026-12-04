# Previews and reviews: how Eleven writes them (draft for Tom)

## What is wrong now

Our day previews and reviews mostly read out the scoresheet. The day five review of the Mixed Team World Cup gives game-by-game scores for more than 30 matches in its prose ("beat Anton Källberg 12-10, 14-12 before losing the third 12-10"), walks through the event group by group and tie by tie, and gives every result roughly equal weight. The week's real stories show up only as passing clauses, if at all:

- China winning without Fan Zhendong, and with Wang Chuqin saying he has come out of a slump;
- Russia playing a world team event for the first time since the 2022 ban;
- Britain's first appearance at the event;
- Taiwan relying on teenagers after Lin Yun-Ju and Cheng I-Ching withdrew;
- Japan's case for being the team that can push China;
- the format's rehearsal for LA28.

Some of this comes from UPDATE.md, which tells writers to reach the word count with "full results with game scores", and gives the preview a set of fixed sections. Both rules would change (see the end).

## What other outlets do that we don't

- **The result is the start of the story, not all of it.** In a Guardian day report, the scene and the frame come first and the exact score appears a few paragraphs down. Each match gets one turning point (a chip-in, a missed short putt) rather than its card. The longest passage goes to the most dramatic contest.
- **History tells the reader how big it is.** The same report uses one striking fact (how often a team with this lead has gone on to win) to say what the day means.
- **Previews are built on questions.** The Athletic's Grand Slam previews give each storyline a question as its heading and use numbers only to support a point. ATP Tour's scouting reports pick their storylines by type: records, ranking races, rivalries, form, the draw, young players and a handful of first-round matches.
- **Stage previews argue.** Cyclingnews describes the terrain, recalls what happened last time and says who it suits and why. The exact data goes in a list at the end.
- **Reports are about the people, not a play-by-play** (advice from the FA, SCMP Young Post, Times reporter Rick Broadbent). Reuters at Paris 2024 made a table tennis day about the Lebruns turning a football crowd, Zidane included, into fans. NBC wrote about a 61-year-old world champion from 1983 losing to Sun Yingsha after helping her train that week.

## The rules

### 1. Scores live in the results list

- Prose gives the match score ("won 3-1", "8-7"). Game-by-game scores appear in prose only when the score is itself the story: a 20-18 game, an 11-0, a decider at 14-12, a comeback from 0-2. That means **no more than three per article**.
- `## Results in full` keeps every score, as now.
- Whatever doesn't make the story goes in a short round-up paragraph that covers several ties per sentence: "Elsewhere, Romania beat Poland and Croatia edged India in the last game of their tie."

### 2. Start every event with its storylines

When an event begins, write its four to six storylines into `data/story-ledger.json`. For the Mixed Team World Cup that is the list above.

- Every preview and review **moves at least two of them on**, and says where each one now stands ("Russia are a game away from the semi-finals they were told they would never see again" needs sources; "Russia need to win and hope" doesn't).
- New storylines join the list as they appear, such as a teenager's run or an injury.
- By the end of the event, every storyline has had its answer.

### 3. A review leads with a story, not a tally

- **Intro:** the one moment or person of the day, told as a scene where we have the material for it (a run of points, a timeout, a comeback, a quote). The score comes in the first or second paragraph.
- **Paragraphs 2 to 4:** what it means for the event and for one of the storylines, with one number that shows how big it is: the last time it happened, a ranking gap, a streak.
- **Then** two or three sections, **each headed by the story rather than the group** ("Russia's long way back", not "Group 2"). Each section is about one match or one thread, with a turning point and a quote.
- **Then** the round-up paragraph, results in full and what's next.
- Both draws, men's and women's, get equal weight, as now.

### 4. A preview makes an argument

- **Intro:** the question the day answers ("France and South Korea have beaten everyone except China. On Friday one of them stops.").
- **The match that matters:**
  - the head-to-head (last meeting, overall record, where they met);
  - the styles (a chopper against an attacker, two left-handers, a pairing that has never lost);
  - form this week;
  - what each side needs;
  - who has the edge and why, as Eleven's judgement based on the evidence. No odds and no betting language.
- **Two or three storylines** carried forward, each with something new to say.
- **One to watch:** a lesser-known player or pairing, with a reason.
- **Order of play and how to watch** at the bottom, as compact lists.

### 5. Colour from sources only

Eleven isn't in the hall, so colour has to come from what we can check. Never invent a reaction, a crowd noise or a gesture. Sources:

- **Point-by-point data** (`data/pbp`): runs of points, a timeout at 3-8, saved game points, the longest rally where it is recorded.
- **Match cards:** length, timeouts, yellow cards.
- **Official photos and highlights titles,** and what reports describe: the crowd, the celebration, the coach on the bench.
- **Quotes,** following STYLE.md: several voices, winners and losers, sought out in Chinese, Japanese, German, French and Korean outlets.

### 6. One line of who each player is

The first time a key player appears, give one fact beyond their ranking: their age, where they come from, what happened last time at this event, a recent title, a return from injury.

Ranking numbers are for the players who matter to the story. Don't attach a ranking to every name.

### 7. A point of view, plainly told

Keep the Guardian sport voice. Analysis can reach conclusions ("Germany look the likelier team, because..."), as long as the evidence is on the page.

Dry wit is fine. Tabloid verbs and hype words are not (see STYLE.md).

### 8. Vary the shape

Over an event, previews rotate through:

- the standard shape (above);
- "the tie that decides it", a single-match preview with the rest in brief;
- a player-led preview built around one person's day;
- a question-led preview with three questions as subheadings.

Reviews can likewise be led by a match, a player or a team's day. No two consecutive pieces should open in the same way.

### 9. Headlines name the story

- One story per headline: "Kallberg nearly costs France their semi-final" rather than "China and Japan win their groups as France edge Sweden 8-7".
- The "Mixed Team World Cup day five" label goes to the kicker and slug, not the headline.
- The standfirst carries the second story.

### 10. Length follows the material

- Keep 400 words as the minimum for Google, but reach it with context, history, quotes and analysis, never with game scores.
- If a day really has only one story, write a shorter review and fold the rest into the round-up and results.

### Before publishing

- Could a reader have got this article from the results page? If yes, rewrite.
- Does the intro name a person and a moment?
- Have at least two storylines moved on?
- Are there no more than three game-by-game scores outside the results list?
- Is there at least one fact that isn't in the results (history, a quote, the head-to-head, a run of points)?
- Is every piece of colour sourced?

## What it would look like

**Day five review, current intro:** "China and Japan made sure of first place in their groups at the Mixed Team World Cup in Chengdu on Thursday, both finishing the day with eight wins from eight, while France beat Sweden 8-7 in the last game of the tie..."

**Same facts, new approach:**

> Christina Kallberg, ranked 87th, came closer than anyone this week to costing France a place in the semi-finals. Her straight-games win over Jia Nan Yuan, 51 places above her, put Sweden 5-4 up on Thursday morning in Chengdu, and France needed all 15 games of the tie to recover. Charlotte Lutz and Prithika Pavade lost the first game of the deciding women's doubles 14-12, then won the next two.
>
> It keeps France level with South Korea going into Friday's meeting that decides second place in Group 1. Both have lost only to China, who have won all eight of their ties.

## Changes to make once you've approved this

- Add this as a section of STYLE.md.
- In UPDATE.md:
  - replace the fixed preview and review sections with these structures;
  - remove "full results with game scores" as a way to reach length;
  - add the storyline-ledger step at the start of each event.
- Rewrite the day six preview (and, if you want, the day five review) as the first examples, so the rest of this event uses the new approach.
