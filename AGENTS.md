# AI / Codex Working Instructions

## Mandatory V2 workflow gate

- Before creating a new site or starting research, read `workflow/00_START_HERE.md`, present the visual guide to the user, obtain explicit approval and record it. Do not infer approval.
- Follow `workflow/00-08_WORKFLOW.md`, numbered stage contracts, approved policies and schemas. The catalog is the tracking source of truth; the Markdown vault is the content source of truth.
- Keep `workflow/`, `content-planning/` and `.travel-private/` outside the Quartz content allowlist. In a public repository, even non-published tracked files are public. Never commit personal trip data; use ignored local `.travel-private/` only.
- Preserve the existing design, Quartz pin, source/image policies and content paths. Do not upgrade existing sites automatically.
- Use the city-guide format by default for urban walks: ordered places, a Leaflet/OpenStreetMap map and explicitly approximate distance and time. A guidance line may illustrate the measured walk: mark uncertain stretches and break the line at known unusable or unresolved connections. Verify specific access risks proportionately; never provide directions through a known unresolved connection. A verified continuous route still requires R3 with independent Q4/Q5. See [05C](workflow/05C_ROUTE_VERIFICATION.md). No Git writes or deployment without explicit authorization.

## Purpose

This repository is a reusable Hebrew travel knowledge vault. It serves first as an Obsidian vault, second as the content source for a Quartz site, and third as a GitHub repository published with GitHub Pages.

The Markdown vault is the source of truth. Publishing tooling must adapt to the vault, not force a content reorganization.

## Repository map

- `00-Index/`: navigation and thematic indexes.
- `01-Destination/`: destination places and background notes.
- `02-Day-Trips/`: regional/day-trip content.
- `60-Nature/`: nature topics when useful.
- `70-People/`: people who materially explain places or themes.
- `80-Routes/`: routes linking existing place notes in visit order.
- `90-Reference/`: policies, trip facts, decisions and verification queue.
- `Templates/`: canonical note templates.
- `assets/`: publishable images/photos and license registry.
- `quartz-overrides/`: only travel-site customizations over pinned Quartz.
- `scripts/`: local/CI preparation and build scripts.

## Content rules

- For historical quotations follow [Source Policy](90-Reference/Source-Policy.md#ציטוטים-ממקורות-היסטוריים). Verify the original passage, edition, exact locator and reuse rights. Preserve Hebrew wording and label Hebrew translations of foreign sources. Keep New Testament quotations outside this rule.
- Keep Markdown valid in Obsidian and preserve WikiLinks.
- Use English/ASCII-friendly filenames; reader-facing content may be Hebrew.
- Do not invent coordinates, opening hours, ticket prices, ratings, dates or citations.
- Distinguish stable facts from time-sensitive operational information.
- Every substantive note should end with `## מקורות`.
- Tags supplement semantic WikiLinks; they do not replace them.
- Preserve front-matter meaning: `visit_status`, `content_status`, verification dates and `recheck_before_visit` are distinct concepts.

## Images

Follow `90-Reference/Image-and-License-Policy.md`. Do not publish an image unless reuse rights and attribution are known. Keep the central registry in `assets/licenses/images.yml`.

For every archaeological illustration or historical reconstruction, including AI-generated images, cutaways and exploded views, apply the mandatory pre-generation visual research and post-generation comparison gate in `90-Reference/Image-and-License-Policy.md` (section `איורים ארכאולוגיים ושחזורים היסטוריים`). Compare the actual final image with photographs of surviving evidence and authoritative archaeological sources; distinguish surviving, reconstructed and schematic elements. Correct or withhold materially inaccurate images before publication. This applies to Markdown and standalone HTML guides alike.

## Quartz / publishing

- Use Node.js 24 LTS from `.node-version` and Quartz v5.4.2 from `QUARTZ_VERSION`. The build scripts install the locked upstream packages and run the Quartz plugin installer.
- Configure Quartz in `quartz-overrides/quartz.config.yaml` and wire custom components in `quartz-overrides/quartz.ts`. Keep the Obsidian source paths and check both canonical lowercase URLs and legacy case redirects on case-sensitive output.
- Put site-specific branding, theme, navigation, home sections and component switches in `site.config.json`. Validate it with `node scripts/site-config.mjs` and follow `SITE_CONFIGURATION.md`.
- Do not commit `.quartz-runtime/` or generated `public/` output.
- Keep Quartz pinned unless an explicit upgrade task validates a newer version.
- Do not move the vault into the runtime. Build scripts create a temporary content copy.
- For layout/configuration changes, validate both Obsidian authoring and rendered RTL pages.
- Use the shared Leaflet/OpenStreetMap route map on every published route. Provide a Google Maps coordinate-search link for every valid station, independently of walking-route verification. Keep automatic walking links limited to explicitly verified routes without access gaps, and otherwise use only separately reviewed walking links. Follow the map requirements in [stage 05C](workflow/05C_ROUTE_VERIFICATION.md).

## Scope discipline

Make the smallest change that satisfies the task. Do not rewrite unrelated travel content during tooling work. Before broad renames or link changes, scan affected WikiLinks.
