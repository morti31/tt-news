# Eleven style guide

Eleven writes like the Guardian's sport desk at its best: clear, confident and vivid, with the facts doing the work and a writer's eye choosing which facts lead. News and features share one voice; features have more room, not more licence (see "News with a feature writer's eye" below). This guide applies to every short story, full article, feature and guide. Where something isn't covered here, follow the [Guardian and Observer style guide](https://www.theguardian.com/guardian-observer-style-guide-a).

## Attribution

- **Don't attribute what happened.** Results, scores, who plays whom, times, line-ups, records and confirmed withdrawals are facts: state them. Write "Lebrun won 14 of the next 17 points", never "Lebrun won 14 of the next 17 points, according to tennis2table". Keep the source in `sources`, not in the sentence.
- **Do attribute** quotes, opinions, claims that only one outlet has, things not yet confirmed, reasons for an injury or withdrawal that the player or federation hasn't given, and conflicting reports. "Chinese media reported" belongs only where the fact itself is in doubt.
- When a fact is in doubt, say once that it is, then move on. Don't attribute every following sentence.
- Quotes: "said" for news, in the past tense. Name where translated quotes come from the first time ("she told Sina Sports"). Give foreign-language quotes in English only, marked "(translated from French)" or similar; never print the original words as well. Reported speech needs attribution once per paragraph, no more.
- Never write "Eleven understands", "Eleven has learned" or similar unless we have our own sourcing.
- **Unconfirmed announcements.** Never write about what Eleven has or has not seen ("Eleven has not yet seen the club's own post"). When a report rests on a source we could not check against the club, league or federation, say what is known about the announcement itself: "No official announcement has been made as of yet" where the club, league or federation has said nothing, or "The club has not yet confirmed the move" where only third-party reports exist. Say who reported it (once), then move on.

## News stories

- **The intro is the news.** One sentence, ideally under 30 words, saying who did what. Lead with the most important or surprising thing, usually a name and a result, told with a detail that makes it vivid (see "News with a feature writer's eye").
- **Second paragraph** adds the key detail: the score, the turning point, what it means.
- **Then** quotes, context and the other results, in order of importance. Keep every paragraph to one idea, one to three sentences.
- **End** with what happens next (the next opponent or session), told so that it lands as the story's last beat. No summing-up line.
- Story cards (`summary` in news.json): one sentence, intro style, different from the article's standfirst.
- Quick updates (see UPDATE.md): one sentence of summary, then up to four short paragraphs. Same style rules.
- Length: a full article is at least 400 words (see UPDATE.md); short news is a quick update. Reach it with facts, results, context and quotes, never padding: a longer article must still have one idea per paragraph.
- Match reports describe the match: the moment it turned, the run of points, the comeback. One vivid detail beats three scorelines. Give the full scoreline once, for the main match.

### Storylines: find the news in the results

Every report and preview should look for the story behind the scoreline, using what Eleven has already reported (earlier articles, features, the rankings, the event pages) as well as the sources. Read the site first. When one of these applies, make it a main thread, near the top, not a passing clause:

- **A return from injury or a break.** Say what the injury was (if reported), how long the player was out, what they missed and where they were ranked before and now. In the match report, look for signs of rust: slow starts, lost leads, wasted game points, short rallies, anything the player says about rhythm, stiffness or confidence. Never invent a physical problem; describe what the match showed and what the player or reliable reports said. Follow it in the next round's preview and review.
- **A withdrawal or injury during an event,** and what it does to the draw.
- **A former world No 1 or champion** losing early, or a run of defeats.
- **A first:** first title, first win over a top-10 player, first final, first medal for a country.
- **Revenge or a repeat:** a rematch of a recent final, someone reversing last week's result.
- **Teenagers and veterans** beating established players; a big age gap.
- **Ranking consequences:** a result that will change the world No 1 or a top-10 place.
- **Home players** at a home event, and the home nations (England, Scotland, Wales).
- **Streaks:** unbeaten runs, a run of titles, a player who has not dropped a game.

Link to the earlier Eleven story that set the storyline up.

## News with a feature writer's eye

News stories and full articles use the same voice as the features: precise, alive, with a point of view. The difference is length and speed, not quality. A news story still leads with the news, but the reader should finish it knowing why it mattered and having seen the moment, not only the score.

- **Find the scene, then the news.** In a full article, review or report the intro can be a sentence of scene ("Hina Hayata had lost all six of her matches against Wang Manyu, and on Friday morning she was a point from a seventh defeat"), as long as the result arrives by the end of the first or second sentence. Quick updates keep the news in the first sentence, but give it one telling detail.
- **Colour comes from facts, not adjectives.** The 18-16 decider, the 68 minutes, the match point saved at 2-3, the six straight defeats beforehand, the timeout at 3-8: specific, checkable details do what "thrilling" and "dramatic" can't. All colour is sourced (see "Colour from sources only").
- **One line of history in every article.** The last time it happened, the previous meeting, what the player did at this event a year ago, the record it equals. Check the match database (`data/matches`) and earlier Eleven stories for it. A full article of 400 words or more should carry at least one fact from before this season.
- **Let the players talk.** Quotes with voice, two or three sentences where the source has them, from the winner and the loser. Introduce the speaker, then let the quote carry the feeling; don't paraphrase it again afterwards.
- **Say what it means.** One sentence of judgement, backed by the evidence on the page: what the result does to the rankings, the draw, a rivalry, a career. Never neutral to the point of saying nothing.
- **Rhythm.** Mix short sentences with longer ones. A short sentence after a long one lands a point. Avoid three paragraphs in a row with the same shape (name, score, round).
- **Endings that land.** End on what happens next, but make it the last beat of the story rather than a fixture line: "She plays Kuai Man on Saturday, the player who beat her in Hong Kong a year ago" rather than "She plays Kuai Man next."
- **Atmosphere and tension (loosened 11 December 2026).** Write the drama. Build tension the way a good match report does: put the reader inside the score ("Hayata was a point from a seventh defeat to the same opponent"), slow the sentence down at the turning point and speed it up when the match runs away, hold the result back to the end of a paragraph when the story is a comeback, and use the stakes (a final, a ranking place, a streak, a rivalry, a home crowd, a player's age or comeback from injury). Strong, physical verbs are welcome (scrambles, claws back, hangs on, wobbles, hauls level, slams the door), as are present-tense scene sentences in a feature opening, short sentences after long ones, and a line of dry or dark wit. Describe the hall, the crowd and a player's body language when a report, the broadcast, an official photo or video shows it, and write it as plain fact without saying how we know ("she raised both fists and made a V-sign to the camera"). Don't add "reported", "according to" or "the broadcast showed" to colour. Inference from the numbers is also fair game: a 9-6 lead lost over four games reads as a match slipping away, and a saved match point reads as nerve.
- **The one line that stays.** Never state as fact something Eleven cannot check: a thought, a feeling, a noise, a gesture or a weather detail that no source gave. Dramatise what is on the record; don't invent what is not. Keep exclamation marks out and the hype-word list in House style (stunning, showdown, clash and the rest) closed, and keep tabloid verbs ("batters", "annihilates") out of headlines.

Before publishing any article, ask: would this paragraph read well in a feature? If it reads like a results feed, rewrite it.

## Shocks and upsets

Every news run reads `data/upsets.json` first (rebuilt on every build by `tools/upsets.py` from the WTT results and the Bundesliga and T.League rubbers of the past four days). It ranks singles results by how unlikely they were, from the world ranking gap, and lists the extra angles (the winner's age, the round and the match labels below). It also labels every recent match and league tie by how it was won (see "Match labels"). The level decides how the result is written.

**Shock** (a top-10 player beaten by someone outside the top 100, a top-3 player beaten by someone outside the top 50, or a winner ranked 25 times lower). This is the story, whatever else happened that day:
- It gets its own story, never a line in a team or day report. If a quick update has already gone out without it, upgrade it.
- The headline names the winner, the gap and the victim, in that order of surprise, and says it was a shock: "16-year-old Yuta Ito, ranked 368th, stuns world No 1 Sora Matsushima". No competition prefix with a colon ("T.League:"); put the competition in the standfirst.
- Verbs with force: stuns, shocks, knocks out, topples, ends (a run). Use "shock" or "stunning" once, in the headline or intro, not both.
- The intro is the gap: age, ranking, who they beat, how. The second paragraph gives the score and the moment it turned. The third tells the reader how big it is: the last time the loser lost to someone ranked that low, their record this season, what the winner had done before (a youth title, a first senior event).
- The team result, the other rubbers and the table go lower down.
- Mark it `"top": true` in news.json so it leads the home page, and add the winner to `data/tag-registry.json` if they are new.

**Upset** (a top-50 player beaten by someone ranked five or more times lower, or a top-10 player beaten by someone outside the top 30): lead the story with it, put it in the headline ("Szudi stuns Togami as Dortmund..."), and say plainly that it was an upset.

**Notable** (a top-100 player beaten by someone ranked three or more times lower): mention it high up in the report, with both rankings, as a surprise. It does not need its own headline.

Never call a result a shock when the numbers mislead: check whether the loser was injured, returning, resting players or playing a dead rubber, and whether the winner's ranking is low only because they are new to senior events, returning from a break or out of the rankings by choice (Fan Zhendong). Say so in the story, and drop the shock framing if it no longer holds.

### Match labels: how the match was won

`data/upsets.json` also labels every recent singles match involving a top-300 player or played in the Bundesliga or T.League (`matches`), and every finished league tie (`ties`), from the score, the game-by-game points, the match length and the match database. Each label has a trigger and the words that go with it. Use the label in the headline or intro when it is the most striking thing about the match, with its number. These are BBC and Guardian register: forceful, never tabloid (no "batters", "annihilates", "hammers" as a verb).

| Label | Trigger | Words |
|---|---|---|
| sweep | No game dropped (3-0, 4-0) | sweeps, wins in straight games, without dropping a game |
| hammering | A sweep with every game won by six points or more | crushes, routs, demolishes, thrashes; give the points dropped ("dropped eight points") |
| routine | The favourite wins with no deuce game and no decider | eases past, cruises, breezes through; never in a headline unless nothing else happened, never for a final |
| ground out | 60 minutes or more (best of five) or 75 or more (best of seven), or three deuce games in a match that was not a sweep | grinds out, outlasts, battles past; give the time ("after 71 minutes") |
| comeback | The winner was two games down or more (0-2, 1-3, 0-3) | comes from two games down, fights back, recovers from 3-1 down. "Reverse sweep" only for exactly 0-2 to 3-2 |
| collapse | The same match from the loser's side | lets slip a 2-0 lead, throws away a 3-1 lead; use it when the loser is the bigger name |
| edged | The match went to a deciding game | edges, squeezes past, a five-game thriller, a seven-game epic; "in a deciding game won 12-10" |
| saved match points | Only when point-by-point data or a source says so; the scores alone cannot prove it | saves match points, wins from match point down, saves three match points |
| 11-0 game | A game won 11-0 | "won a game 11-0", rare at this level and worth a line |
| sudden death | A T.League game settled 11-10 on its single deciding point. The T.League has no deuce in most games, but deciding games can go to deuce (Ito beat Matsushima 12-10 in a decider), so check the score before saying "sudden death" | on the sudden-death point |

### Points in a row

A run of points won in a row is a detail, never the lead. It can lead (headline or intro) only when it decided the final game of the match ("won the last six points of the deciding game from 5-8 down"). Lower in a report it earns a line only when it changed a game: it turned a deficit of two or more into a lead, saved game points, or came straight after the player had lost the previous game. A run that only stretched a lead (1-2 to 9-2) is left out of the prose. The same rule applies to the automatic live text (`livetext.js`).

### Match labels: what the result means

| Label | Trigger | Words |
|---|---|---|
| scare | A favourite taken to a decider by someone ranked three or more times lower | survives a scare, is pushed to the limit, is taken the distance |
| streak | A winning run reaches 10, 15, 20..., or a run of 10 or more ends | a 20th straight win, extends unbeaten run, ends X's 21-match winning run |
| revenge | Beats someone who beat them in the past 12 months | gains revenge for last month's defeat in Chongqing |
| first | First win over a current top-10 player since 2021, or a first title or final (check) | maiden title, breakthrough win, first win over a top-10 player |
| perfect week | Wins the title without dropping a game in the event | wins the title without dropping a game all week |
| champion out | The defending champion or top seed loses (check the draw and last year's event page; not labelled automatically) | defending champion crashes out, top seed falls |

### Match labels: team ties

| Label | Trigger | Words |
|---|---|---|
| team whitewash | Tie won without losing a rubber | whitewash, wins 3-0 without dropping a rubber |
| final rubber | Tie decided in the last rubber | decided in the final rubber, came down to the last match |
| team turnaround | Team won from two rubbers down | fight back from 2-0 down |

**Guardrails.** One label per headline, carried by its strongest number ("from two games down", "in 71 minutes", "dropped eight points"). Never "hammering" or "crushes" when any game went to deuce. Never "routine" for a final. Vary the verbs within a day's coverage, so no two headlines on the same day share one. A label never outranks a shock or upset: lead with the gap, then the manner ("16-year-old ranked 368th stuns world No 1 on the sudden-death point").

### Writing the news: patterns

These apply to every news story, and most of all when something unexpected happened.
- **Lead with what nobody expected.** Ask what a fan would text a friend. A favourite winning is rarely the news; how they won, who nearly beat them or what it means is.
- **Numbers that do the work go in the headline:** the ranking ("ranked 368th"), the age ("16-year-old"), the score when it is dramatic ("from 3-0 down"), the streak ("ends 21-match run").
- **Strong, specific verbs.** Beats, stuns, edges, survives, saves match points, crushes, ends, sets up. Avoid "claims victory", "secures win", "is victorious".
- **One story, one angle.** If a match day has two big stories, write two stories rather than one headline that tries to hold both.
- **Context makes the scale clear:** a first ever, the last time it happened, a record, a ranking change. Check the match database and earlier Eleven stories for it.
- **Reaction.** For a shock or an upset, look hard for what the winner and the loser said (club and league sites, Japanese, German and Chinese outlets) and quote it high up.
- **Follow it.** A shock creates the next story: the winner's next match, the loser's response, the ranking change. Set it up in the closing paragraph and come back to it.
- **Titles by outsiders** (a WTT champion ranked outside the top 100, a first-time winner, a qualifier or wild card going all the way) follow the same rules as a shock: say how far down the rankings they started, and lead with it.

## Previews and reviews: the storyline rules (approved by Tom, 3 December 2026)

These apply to every day preview and day review, and to match-day pieces about team events. They sit on top of the rest of this guide. A day piece that reads like the results page is not finished.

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

Eleven isn't in the hall, so every detail of colour has to be something we can check or a plain inference from the numbers. Never state an invented reaction, a crowd noise or a gesture as fact. Within that, be generous: the more of these sources a piece uses, the more it should feel like being there. Sources:

- **Point-by-point data** (`data/pbp`): runs of points, a timeout at 3-8, saved game points, the longest rally where it is recorded.
- **Match cards:** length, timeouts, yellow cards.
- **Official photos and highlights titles,** and what reports describe: the crowd, the celebration, the coach on the bench.
- **Quotes,** following STYLE.md: several voices, winners and losers, sought out in Chinese, Japanese, German, French and Korean outlets.


### 6. Say how the match went (Tom, 13 December 2026)

Every key match in a review, and the form of the main players in a preview, should say how it was played, in plain statements with no attribution. Write "Sun dominated on her backhand", "Moregardh's chopping was consistent all the way through", "Sun was in control, then the momentum changed", not "reports said Sun dominated" or "according to...".

- **Where it comes from:** the point-by-point data (who led and for how long, the runs that turned a game, how often a player won on her own serve or receive, a lead thrown away, the games that were close and the ones that weren't), the match card, and what published reports and interviews say about the play (a shot that decided it, a tactic that worked, a player's chopping, backhand or serve). Take the point from those sources and put it in Eleven's own words. Never copy a report's phrasing.
- **Look for deeper stats after the match.** For each key match, check beyond our own data for more detailed numbers once it is over: WTT's match page and the event's official results and statistics pages, the federation or organiser's report, and published match analyses and post-match interviews (in the players' own languages where they are likely to say more). Useful figures include points won on serve and on receive, the longest rally, points by rally length, the lead at each stage, and run lengths. Use a figure only if a source states it or we can work it out from `data/pbp`, and say it plainly ("Sun won 14 of 18 points on her own serve"). If a stat can't be found for a match, describe its shape from the scoring instead.
- **Only what the sources support.** If the scoring shows a player won nine of the last ten points of the third game, "took control of the third game" is fine. A named shot, such as the backhand or the serve, goes in only when a report or the point data (serve and receive win rates) shows it. If neither does, describe the shape of the match instead (a fast start, a comeback, one long game that decided it). Don't invent colour.
- **In a review:** one or two sentences per key match on its shape: who controlled it, where it turned, and what changed. Keep game scores to the three-per-article limit in rule 1 and describe the rest in words.
- **In a preview:** use the same kind of detail from the players' recent matches ("both of her last two wins came from 0-2 down", "he has won most of the points on his own serve this week") so the reader knows how each player has been playing.
- **Vary it.** Don't use the same phrase for two matches in a piece, and don't write a sentence of this kind for every match. Pick the ones where the shape of the play is the story.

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

- Day previews and reviews keep the label at the front: "Mixed Team World Cup day five:" for a review, "Mixed Team World Cup day six preview:" for a preview. After the label, one story: "Kallberg a game from beating France as China and Japan stay perfect" rather than "China and Japan win their groups as France edge Sweden 8-7".
- The whole headline stays under 110 characters, so shorten the story part to fit the label.
- The standfirst carries the second story.

### 10. Length follows the material

- Keep 400 words as the minimum for Google, but reach it with context, history, quotes and analysis, never with game scores.
- If a day really has only one story, write a shorter review and fold the rest into the round-up and results.

### Before publishing

- Read the finished article from top to bottom, as a reader would, after the last edit. Never edit a body by list position, and never publish a rewrite you have not reread. Then run `python3 tools/check_repeats.py data/articles/<slug>.json`, which flags paragraphs that say the same thing, repeated headings and empty sections. Fix anything it reports.
- Structure: any piece over 500 words has a subhead every two to four paragraphs, each naming its story, and the sections run in order of importance. Where two sections are linked, the first sentence of the second picks up the thread from the first. Never leave a long run of paragraphs with no subhead, and never stack subheads over a single line of text.
- No paragraph repeats a fact, a score or a sentence shape already used in another paragraph of the piece. State each point once, where it matters most.

- Could a reader have got this article from the results page? If yes, rewrite.
- Does the intro name a person and a moment?
- Have at least two storylines moved on?
- Are there no more than three game-by-game scores outside the results list?
- Is there at least one fact that isn't in the results (history, a quote, the head-to-head, a run of points)?
- Is every piece of colour sourced?

## Features

- **Register**: Guardian long read and New Yorker: intelligent, precise, sophisticated, with a point of view. Every feature carries substantial historical context, woven through it (see FEATURES.md), and is pitched at newer fans, at both new and established fans, or at expert fans, a third each (see FEATURES.md).
- **Open on a person and a moment**, told as a scene or a single striking fact, not a summary of the argument. Bring in the bigger story by the third or fourth paragraph (the paragraph that tells the reader why this matters now).
- Build the piece around people. Data supports the story; it isn't the story. Give no more than two or three numbers in a paragraph, and round where precision doesn't matter.
- Lists of names and countries go in a chart or a short list sentence, never a whole paragraph of them.
- **Quotes: more of them, and longer.** Let the players speak. A match report or day review should carry quotes from several players, winners and losers, men and women, home players and visitors, not one line from the winner. Each quote from a player or coach can run to two or three sentences (up to about 40 words) when that keeps their meaning and voice; give the full thought rather than a fragment. Use four or more quoted voices in a day review when they exist, and look beyond English sources (tischtennis.de, L'Équipe, Sina, Sohu, Nikkan Sports, Yonhap) for them. Don't quote an outlet's own reporting prose; paraphrase it.
- Let quotes carry voice. Introduce each speaker before the quote, keep quotes exact, and don't follow a quote with a sentence that repeats it.
- Vary sentence length. Short sentences land points; longer ones carry explanation.
- End on an image, a quote or a sharp line that answers or reframes the opening. Never "only time will tell" or a promise of future coverage.
- The method behind original data: one plain sentence ("Eleven checked the birthplace of every player in the top 100").

## Guides

- Answer the question in the first paragraph. Then explain, under subheadings, in the order a newcomer needs.
- Plain, friendly, exact. "You" is fine. Explain every term the first time it appears.

## Headlines and standfirsts

- Sentence case, present tense for news ("Harimoto comes from two down to win Asian title"), no full stop. Active verbs. Name the competition in full (WTT Champions Montpellier, not Montpellier), worked into the sentence rather than as a prefix with a colon where possible.
- Feature and analysis headlines stay evergreen on the page. When a feature is built on the week's news, its `top_title`, shown only in Top stories, leads with that news: "After last week's service-fault row in Istanbul, what makes a table tennis serve legal?" A question is fine there. See FEATURES.md.
- Standfirst: one sentence that adds to the headline rather than repeating it.

## House style (Guardian conventions)

- **Numbers**: one to nine in words, 10 and above in figures; figures for all scores, ages, rankings and points. Start sentences with words, not figures.
- **Rankings**: world No 1 (no full stop), the world No 11. "Ranked seventh in the world" is fine too.
- **Rounds**: first round, last 32, last 16, quarter-final, semi-final, final. Lower case.
- **Scores**: 11-8, 3-1, with a hyphen. A match score in games ("won 3-1"), a game score in points ("took the decider 11-2"). Write "two games to love" only if the phrase helps.
- **Times and dates**: 6.30pm, 11am, midday; 27 October, Sunday 1 November. Say "UK time" or "local time" when it matters.
- **Nations**: South Korea (not Korea) and Taiwan (not Chinese Taipei), except in a team or competition name. "Hong Kong's Doo Hoi Kem". The US, the UK.
- **Words**: teammate, defender, chopper, world champion (lower case), the Olympics, Paris 2024, -ise spellings, organisers. "%" in copy.
- **Names**: full name first, surname after. Keep accents (Félix, Szőcs, Källberg). Chinese, Japanese and Korean names in the order the player uses on the WTT entry list.
- **Second references**: surname only, with no Mr or Ms. For siblings use first names (Félix, Alexis).
- No em dashes. No clichés or hype words: "stunning", "game-changer", "testament to", "sent shockwaves", "showdown", "clash" (as a noun for a match), "landscape", "delve". No "not X but Y" constructions. No exclamation marks.

**Player names.** Write every player's name exactly as their profile has it (the `name` in data/players/<slug>.json), in the same order and with the same accents, never the other way round from another source ("Fang Bo", never "Bo Fang"). The rules live in one place: `data/names.json` (associations that put the family name first, and fixed spellings) and `tools/names.py`, which every sync, the build and the live-score worker use; a profile name automatically wins over the same name reversed. The build prints a "name warning" for any story that reverses a profiled name: fix it before committing. If WTT spells someone differently from their profile, add a line to `fixes` in data/names.json rather than changing it in one place.


## Story times

Everywhere except the story's own byline, publication times read like BBC Sport: "Just now", "5 mins ago", "1 hr ago", "23 hrs ago", "1 day ago", up to "6 days ago", then a date ("8 Nov"). `localtime.js` does this in the reader's browser for every `<time datetime="...T...">` outside `.article-byline` (the full UK date and time is in the tooltip), so new list or card markup only needs a `<time datetime=ISO>` with the full date and time as its text. Fixture times (`data-lt`) and "Updated" lines are left alone.

## "On now" cards

The scores strip's "On now" cards link, best first, to Eleven's event page, Eleven's league page, Eleven's latest story about the event (any story since the event began whose headline or summary names it), WTT's live scores (WTT events only), and otherwise Eleven's schedule. So a story on an event without its own page is what readers reach from the strip: name the competition in the headline or summary ("Europe Cup", "World Para Championships").

## Event links
Link events as /events/<id> with no .html, and use an id that exists in data/events.json (for example /events/singles-world-cup-2027 for the Montpellier World Cup). Check the id before linking.

## Sources are linked inside the text (Tom, 13 December 2026)

Articles published from 13 December 2026 have no "Sources" list at the bottom. Link to the source inside the sentence it supports, as the BBC and the Guardian do: a quote, a figure, a ranking, a result or a claim gets `[the words that carry it](https://...)` on the most natural two to five words, such as the outlet or the page that published it ("told [WTT](https://...)", "[the organisers' results page](https://...)", "[Sina Sports reported](https://...)"). Link each source once, at its first useful mention, and prefer the original page (the federation, organiser, player's own post or the outlet that ran the interview) over an aggregator. Don't write "as reported by" and don't bunch links at the end. Every quote and every number that isn't common knowledge needs its link. Still fill in `sources` in the article JSON: it is the record used for checking and for the build, and isn't shown on pages that carry inline links. Older articles keep their Sources list until their text has its own links.



## Don't attribute our own stats (Tom, 13 December 2026)

Never write "according to Eleven's records", "in Eleven's records", "Eleven's results database" or similar. State the stat plainly and give the period it covers instead: "won four of their five meetings since 2021", "has won 25 of 28 singles matches this year". Where a count only runs from 2021 (match data) say "since 2021"; where a claim like "first final" can't be checked beyond the data, drop "first" unless a published source confirms it.
