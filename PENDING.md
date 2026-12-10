# Pending checks

Leads that a news run could not confirm. Every run rechecks these first (see UPDATE.md, step 2): publish and delete when confirmed, delete when shown wrong, otherwise update "last checked". Drop after 7 days unless the fact will confirm itself later.

Format: `- [first seen] Claim. Source of the claim. Checked: ... Would confirm it: ... Last checked: ...`

## Open




## Waiting on events (will confirm themselves)



- [2026-11-14] ETTU Champions League Men last-16 return-leg dates (December): only Düsseldorf v Pontoise-Cergy (18 December) is in `data/clubs/cl-men.json`. Add the other seven when ETTU or the clubs publish them. ETTU says Bogoria v Santa Tecla is in Poland in December, no date yet.
- [2026-11-15] ETTU Champions League Women Stage 2 rounds 3 and 4 (15-16 and 19-20 December): pairings and times not yet in `data/clubs/cl-women.json`. Add them when ETTU publishes the fixtures.
- [2026-12-10] T.League women's standings did not yet include Kyushu Karina's 4-0 win at Kyoto (10 Dec) when the story was published. Once `data/clubs/tleague-women.json` shows Kyushu on 13 points, rerun `python3 tools/league_table.py tleague-2026-27-hirano-kyushu-karina-sweep-kyoto-kaguya-rise tleague-women "T.League standings after Thursday's match" --round League` and check the round shown, then delete this line.
