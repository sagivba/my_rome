# ROUTE-0025 / R05: alternative A, Vienna-model visitor guide

Publication authorized 2026-12-08 for an ordered visitor guide only. Base `35572c0994b430440211899b70660055bd01193e`; PR #60. R1 remains; continuous-walking Q4/Q5 stay open. The five Q1-approved public stops, in order, are PLACE-0052, PLACE-0054, PLACE-0027, PLACE-0049 and PLACE-0048. PLACE-1106 is contextual only. Place pages were not changed.

## Retained calculations and mapping

The two input reports are R05_CONTINUITY_REVIEW.zip and R05_ALTERNATIVE_A_FOLLOWUP.zip. The extracted `alternative_a_geometry.json` exactly matches the second archive and retains the selected coordinates, node and way IDs, and tags from the first archive. See [baseline review](BASELINE_REVIEW.md) for the superseded 2.83 km measurement and archive provenance. No remeasurement. © OpenStreetMap contributors, ODbL 1.0; snapshot 2026-12-02. https://www.openstreetmap.org/copyright

1. Original legs 1 and 4 unchanged: 597.105 m and 50.452 m. Selected legs 2 and 3: 601.344 m and 1760.469 m. Exact original sum for alternative A: 3009.369 m, 41:48 modeled at 1.2 m/s; the distance includes the suppressed edges.
2. Emporium exterior viewpoint candidate, OSM node 13408348516: 41.8812999, 12.4737316. The pin is on a mapped sidewalk; the sightline and current access are not verified. The special-opening entrance near Via Romolo Gessi is independent of the pin.
3. Seven separate advisory polylines. For both traversals near Via Rubattino omit every edge of 894251602. On the ascent omit crossing 973348307 and way 106205318; the downstream Via di Santa Sabina lines are advisory. No replacement connectors or walking links. Retained map SHA-256 `30ad56194582539ad191d2258351e6706112ad4f5c88ed90689acd3b21e840df`.
4. No current crossing imagery, full ascent DEM or ascent transit measurement. December special opening dates and the authority link remain in the guide, with those visits excluded from the modeled distance.

## New corroboration
- Rome mobility agency, updated 2026-10-02, confirms cycle network running from Lungotevere Testaccio along Via Rubattino: https://romamobilita.it/piani-e-progetti/progetto-pista-ciclabile-al-campo-boario/ . Not proof of pedestrian signal or individual crossing condition.
- Municipal 2023 traffic-signal maintenance inventory lists installation 01208, Lungotevere Testaccio/Via Rubattino (indexed page 92; screenshot retrieval failed): https://www.comune.roma.it/web-resources/cms/documents/QG20230025985ALL._PROT._50854_DISCIPLINARI_TECNICI_CDS__2023_RSM.PDF#page=92 . Historical evidence for junction signal, not for operation or pedestrian phase of specific OSM way 894251602.
- City notice 2024-04-05 identifies Clivo dei Publicii as historic walk to Aventine, Roseto, Orange Garden, Santa Sabina: https://www.comune.roma.it/web/it/notizia/giubileo-sanpietrini-la-passeggiata-storica-aventino-.page . Later notice confirms cobblestone work took place: https://www.comune.roma.it/web/it/notizia/via-di-san-teodoro-nuovi-sanpietrini-e-marciapiedi.page . Neither proves continuous segregated sidewalk.
- Secondary guide explicitly reports sidewalk on Clivo dei Publicii, but calls it asphalt; that description conflicts with city's reported cobblestone replacement, so not adequate current physical evidence: https://www.estateromana.com/proposte/aventino-cosa-vedere/ .
- ATAC maintenance notice for 2026-10-05 to 2026-10-18 includes Clivo dei Publicii and Via di S. Sabina: https://www.atac.roma.it/utility/atac-sosta . Period expired; not proof of present clearance.
- Official Emporium page confirms part of ruins hidden by river walls and trees, site only open on special occasions: https://www.turismoroma.it/en/places/emporium-ancient-river-port-testaccio . Sightline from candidate sidewalk not established.

## Exact unresolved checks
1. OSM 894251602, candidate traversals 41.8807953,12.4730226 to 41.8808369,12.4730789 (leg 2), then to 41.8809368,12.4729483 (leg 3). Archived crossing=uncontrolled, foot=designated, cycleway. Historical junction signal does not resolve discrepancy. Review location 41.8808369,12.4730789.
2. OSM 973348307, 41.886626,12.4823864 to 41.886659,12.4824479: uncontrolled designated-foot crossing. Exact current imagery not found.
3. OSM 106205318, 41.886659,12.4824479 to 41.8852916,12.4824106: residential, no sidewalk tag. Municipal walking-route corroboration; no exact continuous sidewalk evidence. Via di Santa Sabina ways 24468734/24468852 likewise lack sidewalk tags in retained data. No requirement to prove every ordinary sidewalk, but the known ascent issue merits targeted check.
4. Emporium candidate 41.8812999,12.4737316: OSM sidewalk node, visibility unverified; no claim of viewing ancient quay.
5. No continuous route verification implied. The report is retained outside the Quartz content allowlist.
