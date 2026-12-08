# Pending checks

Leads that a news run could not confirm. Every run rechecks these first (see UPDATE.md, step 2): publish and delete when confirmed, delete when shown wrong, otherwise update "last checked". Drop after 7 days unless the fact will confirm itself later.

Format: `- [first seen] Claim. Source of the claim. Checked: ... Would confirm it: ... Last checked: ...`

## Open



- [2026-12-02] Wang Manyu had a purple laser pointer shone at her face from the stands while she read the athletes' oath with Félix Lebrun at the Mixed Team World Cup opening ceremony in Chengdu (evening of 29 November), and the organisers are said to have reported it to the police. Sources: Sohu self-media pieces (https://www.sohu.com/a/1108931085_122543322, 1 December; https://m.sohu.com/a/1109358269_121953740, 2 December), Phoenix/ifeng headline (https://sports.ifeng.com/c/8yUpvg88AKj, could not be fetched) and Weibo posts. Checked: no statement from the organisers, the ITTF, the CTTA or Chengdu police found; a Sina piece of 30 November (AI-generated) says no official statement had been made. Would confirm it: an organiser or police statement, or a mainstream outlet (Xinhua, CCTV, The Paper, SCMP) reporting the police report. A quick update if confirmed (crowd safety at a major event, after the Wang Hao abuse case at China Smash). Last checked: 2026-12-08 08:15 UTC (scan at 07:49; Chinese search found nothing official). Previously 2026-12-08 00:20 UTC (scan at 21:56; nothing official). Previously 2026-12-07 20:15 UTC (scan at 18:21; nothing official). Previously 2026-12-07 16:30 UTC (scan at 15:21; searches found nothing official). Previously 2026-12-06 23:21 UTC (scan at 22:46; searches found nothing official). Previously 2026-12-05 00:14 UTC (scan at 23:59; searches found nothing official). Previously 2026-12-04 20:10 UTC (scan at 19:58; searches found nothing official). Previously 2026-12-04 16:55 UTC (scan at 15:26; nothing official). Previously 2026-12-04 12:35 UTC (scan at 11:54; nothing official). Previously 2026-12-04 08:15 UTC (scan at 07:23; nothing official). Previously 2026-12-04 00:30 UTC (scan at 23:50; nothing official). Previously 2026-12-03 20:40 UTC (scan at 19:18; nothing official). Previously 2026-12-03 16:30 UTC (scan at 14:46; nothing official). Previously 2026-12-03 12:40 UTC (scan at 11:45; nothing official). Previously 2026-12-02 20:40 UTC (scan at 19:08; nothing official). Previously 2026-12-02 16:20 UTC (scan at 15:36; nothing official). Previously 2026-12-02 12:20 UTC (Chinese search found no organiser or police statement). Previously 2026-12-02 08:45 UTC.



## Waiting on events (will confirm themselves)

- [2026-12-08] Weekly rankings roundup for the 7 December ranking (week 50) is still due (rule added 7 December after that week's quick update). `data/ranking-brief.json` was still on week 49 at 08:15 UTC; the ranking-breakdown workflow rewrites it on Tuesdays at 09:41 UTC. Next run: once the brief shows week 50, run `tools/rankings_roundup.py` and publish `rankings-roundup-2026-12-07`.


- [2026-11-14] ETTU Champions League Men last-16 return-leg dates (December): only Düsseldorf v Pontoise-Cergy (18 December) is in `data/clubs/cl-men.json`. Add the other seven when ETTU or the clubs publish them. ETTU says Bogoria v Santa Tecla is in Poland in December, no date yet.
- [2026-11-15] ETTU Champions League Women Stage 2 rounds 3 and 4 (15-16 and 19-20 December): pairings and times not yet in `data/clubs/cl-women.json`. Add them when ETTU publishes the fixtures.
