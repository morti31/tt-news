# Pending checks

Leads that a news run could not confirm. Every run rechecks these first (see UPDATE.md, step 2): publish and delete when confirmed, delete when shown wrong, otherwise update "last checked". Drop after 7 days unless the fact will confirm itself later.

Format: `- [first seen] Claim. Source of the claim. Checked: ... Would confirm it: ... Last checked: ...`

## Open

- [2026-12-12] Pro A women matchday 5 (11 December) scores for Saint-Denis v Alliance Nîmes/Montpellier and Lys Lille Métropole v Quimper (Quimper reportedly won, Le Télégramme; Lys 'missed the survival date', La Voix du Nord). Étival 1-3 Grand-Quevilly taken from Vosges Matin ('seul point' for Étival). Checked: web search, FFTT index page. Would confirm: FFTT results or club sites. Quick update on Poitiers' win published 12 December; checked again through web search, fftt.com/pro and Google News (Le Télégramme reports a Quimper recovery, no score seen). Ouest-France returns 403. Last checked: 2026-12-13 08:20 (web search, no score seen; earlier fftt.com/pro through the probe; Ouest-France's report on Quimper v Lille is closed to the fetch tool). Metz 3-2 Le Mans published. Searched again 2026-12-13 12:15, no score seen.
- [2026-12-12] PUT TO TOM: Zhang Jike has accused former China teammate Liu Dingshuo, on a livestream, of selling counterfeit goods, and raised a claim about a match at the 2019 Chinese National Championships; Chinese state outlets are asking for the facts (Sina: https://k.sina.com.cn/article_7879995911_1d5af3207068038ubn.html, https://k.sina.com.cn/article_7879995911_1d5af3207068038wgy.html). Unproven allegations about individuals in a personal feud, so not published. Would confirm: a Chinese Table Tennis Association statement or investigation. No statement seen in the scan or web search. Last checked: 2026-12-13 08:20.



- [2026-12-13] A China Super League club, described as last season's runners-up and with Huang Youzheng in its squad, has posted an appeal for sponsors after running out of money, and says it will pay wages first to keep its place (Sohu and Dongqiudi, via the 13 December scan; club not named in the headlines). Checked: web search, no article text or club statement found. Would confirm: the club's own post or a named report giving the club. Last checked: 2026-12-13 12:15.

## Waiting on events (will confirm themselves)

- [2026-12-13] Women's Bundesliga, 13 December: Fürstenfeldbruck 5-5 Weil and Weinheim 6-3 Kolbermoor (hessenschau.de only, seen 2026-12-13 17:15; Berlin v Langenselbold started 17:00 German time plus). Add to dttbl-women.json (results and table) and publish a league quick update once a second report (tischtennis.de) is out. Checked: web search, tt-damen-bundesliga.de, mytischtennis (429), click-TT (403).
- [2026-12-13] TTBL matchday 10: Werder Bremen 3-1 Bad Königshofen (hessenschau.de) and Fulda-Maberzell v Borussia Düsseldorf (started 16.30 UTC). Publish once ttbl.de or tischtennis.de report them.

- [2026-12-13] ESV Weil's first women's Bundesliga win of the season, 6-3 on 12 December (opponent by the fixtures: TTG Bingen/Münster-Sarmsheim), and an unnamed new signing from Japan (Schwarzwälder Bote, mostly paywalled: https://www.schwarzwaelder-bote.de/sport/sport-kreis-loerrach/tischtennis-1-bundesliga-damen-erster-saisonsieg-und-ein-neuzugang-aus-japan-fuer-den-esv-weil-79850212.html). Checked: web search, tt-damen-bundesliga.de; click-TT returned 403 and `dttbl-women.json` still showed it unplayed. Would confirm: the club sync result, a tischtennis.de report, or the club naming the player. Publish with Sunday's women's Bundesliga results. The 6-3 is now confirmed (tischtennis.de, https://www.tischtennis.de/news/wichtige-punkte-fuer-weil-im-kampf-um-den-klassenerhalt.html, and dttbl-women.json); no Japanese signing named there, so that part is still open. Last checked: 2026-12-13 12:15.



- [2026-11-14] ETTU Champions League Men last-16 return-leg dates (December): only Düsseldorf v Pontoise-Cergy (18 December) is in `data/clubs/cl-men.json`. Add the other seven when ETTU or the clubs publish them. ETTU says Bogoria v Santa Tecla is in Poland in December, no date yet.
- [2026-11-15] ETTU Champions League Women Stage 2 rounds 3 and 4 (15-16 and 19-20 December): pairings and times not yet in `data/clubs/cl-women.json`. Add them when ETTU publishes the fixtures. Berlin eastside v Hodonín (15 December, from the Berlin club's site) added on 11 December; the rest still open. Last checked: 2026-12-11.
