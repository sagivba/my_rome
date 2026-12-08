# ROUTE-0025 / R05 — superseded baseline (not the published guide)

Base commit 35572c0994b430440211899b70660055bd01193e; preparation requested 2026-12-07. No merge or deployment authorized by this request. Proposed manifest entry applies to the visitor guide, not continuous navigation. R1; Q4/Q5 continuous walking remain open. Five Q1-approved, already-public place notes: PLACE-0052, PLACE-0054, PLACE-0027, PLACE-0049, PLACE-0048; PLACE-1106 context only.

## Retained measurement (not recalculated)

Source: MY_ROME_R05_REVIEW.zip, 2026-12-06; 05C_R05_REVIEW.md, R05_measurement.json, R05_retained_evidence.json, route-log.txt. Underlying graph MY_ROME_05C_06_ROUTES_REVIEW.zip, OSM-25537d933b73412d7a95, snapshot 2026-12-02, SHA-256 fbab49a1da75c8ae292b5084017bceb1b2a460b6e4882a7707a56c88bd6b220e. © OpenStreetMap contributors, ODbL 1.0. https://www.openstreetmap.org/copyright

Dijkstra distance-weighted bidirectional eligible edges, no synthetic connections; strict filter avoids unmarked crossings and main roads without eligible sidewalk tags. Strict leg distances 597.1, 755.6, 1428.6, 50.5 m, total before rounding 2831.797054609077 m; 2359.8308788408976 seconds at 1.2 m/s. Base 2648.611163386234 m rejected due to unmarked river crossing (way 1461798864). Strict adds 183.185891222843 m. No live walking link tested. Exact retained eight disjoint advisory polylines and five stops preserved: canonical map SHA-256 3e537ef22be10e85f5461fcfdf9497856d62c926934c2767e820122d4e705398. No continuous line or Walking link.

| Stop ID | OSM node | Reference lat, lon |
|---|---:|---|
| PLACE-0052 | 9362392431 | 41.876733, 12.4808535 |
| PLACE-0054 | 251792000 | 41.8771509, 12.4761411 |
| PLACE-0027 | 13408348515 | 41.8813392, 12.4737852 |
| PLACE-0049 | 266008017 | 41.8841271, 12.4800346 |
| PLACE-0048 | 266008022 | 41.8844552, 12.4801035 |

Unresolved: crossing 1415417790 near Via Romolo Gessi (used both ways); Via Marmorata 127515690 (road-centre geometry with sidewalk=right), 1272507087, 24469121, 24534275 and 24469119 excluded from displayed trace. Complete ascent continuity, public sightlines, curbs, current conditions and full elevation profile not established. Previous overlapping DEM 23–52 m (eight samples, partial only). Retained GTFS 2026-12-02 sample line 719 total 555 s / 302 m walking, line 83 total 458 s / 293 m walking; walking approaches not reverified, no new ascent transit alternative. No access or safety guarantee.

## Official operational source

December notice, published 2026-12-01, rechecked via authoritative indexed content 2026-12-07: https://soprintendenzaspecialeroma.it/istituzionale/aperture-straordinarie-e-visite-guidate-gli-appuntamenti-di-dicembre-della-soprintendenza-speciale-di-roma/
Market archaeology 12, 13, 19, 20 December; port 12, 19 December; 10:00–13:00 Rome local, free, no booking, special openings only, outside the measured guide. Exact addresses in reader note. Other operator/municipal references preserved in reader note from handoff.

## Verification status

Static geometry digest matches retained handoff; five coordinate links; no walking links; scoped release guard and negative regression tests proposed. Full Quartz build, rendered index/search, mobile RTL and actual Leaflet tiles must be checked before merge. No claim of independent Q4/Q5 or full site verification. 
