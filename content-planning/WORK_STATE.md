# Current handoff — Q1 and 05A

2026-12-02. Q1 partial pass (200 approved out of 207). The [computed inventory and backlog](Q1_APPROVED_IDS.json) govern 05A and the downstream research handoff. 05A completed with 200 draft stubs and one draft index. See [CHECKPOINTS.md](CHECKPOINTS.md) for verification and [Q1_PARTIAL_APPROVAL.md](q1-audit/Q1_PARTIAL_APPROVAL.md) for exact open items.

## Historical state

# WORK_STATE — Q1 bounded repair

# Q1 bounded repair — 207 entries

User deferred 21 candidates to next cycle. No new entries, Git writes, branding or publication. All entries remain draft/partial. Five of nine previously open major findings corrected, not independently verified; four remain open.

- Q1-0022 PLACE-0001: fixed — Secondary map coordinate for amphitheatre itself, not visitor entrance. Evidence: https://en.wikipedia.org/wiki/Colosseum ; https://colosseo.it/en/how-to-get-here/
- Q1-0023 PLACE-0002: fixed — Municipal Via Sacra reference for combined Forum-Palatine complex; not center or precise gate. Evidence: https://www.turismoroma.it/en/places/roman-forum-and-palatine ; https://colosseo.it/en/how-to-get-here/
- Q1-0024 PLACE-0003: fixed — Secondary approximate coordinate for Imperial Fora ensemble, not individual forum or entrance. Evidence: https://en.wikipedia.org/wiki/Imperial_fora ; https://www.turismoroma.it/en/places/archaeological-area-imperial-fora
- Q1-0025 PLACE-0016: open — Secondary map coordinate 41.89111,12.47833 differs from municipal reference; bridge geometry not independently established. Do not route from either without verification.
- Q1-0026 PLACE-0019: open — Search excerpts corroborate entrance address Via Portuense 2360 and nearby entrance coordinate, but full operator and secondary pages failed to open; keep existing reference only.
- Q1-0027 PLACE-0020: open — Municipal page reopened and confirms visitor address and pin. Operator search excerpt agrees on Viale dei Romagnoli 717, but full operator page failed to open; independent corroboration remains incomplete.
- Q1-0028 PLACE-1046: fixed — ISPRA coordinate for Via della Stazione di Ottavia 73; approximate property reference, not underground chamber. Evidence: https://www.isprambiente.gov.it/it/attivita/museo/regioni/musei/ipogeo-degli-ottavi ; https://soprintendenzaspecialeroma.it/luoghi/ipogeo-degli-ottavi/
- Q1-0029 PLACE-1083: fixed — Secondary coordinate identifies gate, not municipal square; approximate monument reference. Evidence: https://en.wikipedia.org/wiki/Porta_Maggiore
- Q1-0030 PLACE-0017: fixed — OSM building location used instead of municipal site address; separate park entry PLACE-0020 retained. Independent gate still pending.
- Q1-0031 PLACE-0001: open — Exact copied validation functions run on standalone files only; CLI entrypoint not executed

PASS: original schema copies (Draft202012Validator with formats), 207 unique IDs/paths, source references, scope reconciliation, finding references. Original CLI still not executed. No independent Q1. Gate NOT PASSED.

Next: resolve Q1-0025, 0026, 0027 and 0031; independent review. Do not redo resolved repairs without changed evidence.

## 2026-12-05 — 05D: פולקלור ושימושים מסורתיים

הושוותה חבילת המחקר ל־19 מזהי המינים הקיימים. הוכנו 17 תוספות או התאמות לערכים קיימים, ובהן הקשר אקולוגי מודרני לתוכי הנזירי. שני הירגזים תועדו כתוצאה ללא ממצא מבוסס. המקורות, ההסתייגויות וגרסת הבסיס מתועדים ב[חבילת המחקר](research/05D_rome_folklore_01.md) וב[מניפסט](research/05D_rome_folklore_01.manifest.json). בדיקת פרסום עצמאית Q4 נשארת פתוחה לבודק של ה־PR.

## 2026-12-07 — 05D folklore Q5 editorial corrections (PR #47)

Prepared 17 nature pages on current main. Eight pages received targeted editorial/source corrections. All 165 public release records retained. The original Q2 files are historical snapshots; revised research and manifest use the _q5 suffix. NATURE-0043 and NATURE-0045 remain separate follow-ups without invented folklore. Q4/Q5 gate evaluation and current-head automated checks still required before merge. Gombito source was available as indexed municipal text but direct opening failed; corroborated by Lazio Parks and RAI News. No publication claimed.
