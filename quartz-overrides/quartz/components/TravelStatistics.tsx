import type { QuartzPluginData } from "../plugins/vfile"
import { resolveRelative } from "../util/path"
import type { FullSlug } from "../util/path"
import { siteHref } from "../util/siteIdentity"

export const knowledgePath = "00-Index/Knowledge"

type CatalogNote = { slug: FullSlug; title: string; accessNotice: boolean }
type CatalogProps = { current: FullSlug; allFiles: QuartzPluginData[] }

const knowledgeFolders = new Set(["01-Destination", "02-Day-Trips", "60-Nature", "70-People"])
const numberFormat = new Intl.NumberFormat("he-IL")

function publicCatalog(allFiles: QuartzPluginData[]) {
  const knowledge: CatalogNote[] = []
  const places: CatalogNote[] = []
  const routes: CatalogNote[] = []
  const nature: CatalogNote[] = []
  const other: CatalogNote[] = []
  const seen = new Set<FullSlug>()

  // Quartz passes its filtered files and virtual pages here. Count only source Markdown notes.
  for (const { relativePath, slug, frontmatter } of allFiles) {
    if (!relativePath?.toLowerCase().endsWith(".md") || !slug || !frontmatter ||
        frontmatter.draft === true || frontmatter.type === "index" || seen.has(slug)) continue
    const folder = relativePath.split(/[/\\]/)[0]
    const note = { slug, title: frontmatter.title || slug, accessNotice: frontmatter.tags?.includes("access-notice") ?? false }
    seen.add(slug)

    if (folder === "80-Routes" && frontmatter.type === "route") routes.push(note)
    if (knowledgeFolders.has(folder)) {
      knowledge.push(note)
      if (frontmatter.type === "place") places.push(note)
      if (folder === "60-Nature") nature.push(note)
      if (frontmatter.type !== "place" && folder !== "60-Nature") other.push(note)
    }
  }

  return { knowledge, places, routes, nature, other }
}

export function HomeStatistics({ current, allFiles }: CatalogProps) {
  const { knowledge, places, routes, nature } = publicCatalog(allFiles)
  const catalogHref = siteHref(current, knowledgePath)
  const metrics = [
    { label: "ערכי ידע", count: knowledge.length, href: catalogHref },
    { label: "מקומות ואתרים", count: places.length, href: `${catalogHref}#places` },
    { label: "מסלולי הליכה", count: routes.length, href: `${catalogHref}#routes` },
    { label: "ערכי טבע", count: nature.length, href: `${catalogHref}#nature` },
  ]

  return (
    <section class="identity-home__statistics" aria-labelledby="home-statistics">
      <h2 id="home-statistics">העיר במספרים</h2>
      <ul role="list">
        {metrics.map(({ label, count, href }) => (
          <li key={label}>
            <a class="internal" href={href}>
              <bdi>{numberFormat.format(count)}</bdi>{" "}<span>{label}</span>
            </a>
          </li>
        ))}
      </ul>
      <p>מקומות ואתרים וערכי טבע נכללים בסך ערכי הידע.</p>
    </section>
  )
}

export function KnowledgeCatalog({ current, allFiles }: CatalogProps) {
  const { places, routes, nature, other } = publicCatalog(allFiles)
  const sections = [
    { id: "places", title: "מקומות ואתרים", notes: places },
    { id: "routes", title: "מסלולי הליכה", notes: routes },
    { id: "nature", title: "ערכי טבע", notes: nature },
    { id: "other", title: "ערכי ידע נוספים", notes: other },
  ]

  return (
    <div dir="rtl">
      {sections.map(({ id, title, notes }) => (
        <section key={id} aria-labelledby={id}>
          <h2 id={id}>{title}</h2>
          {notes.length === 0 ? (
            <p>עדיין אין ערכים שפורסמו בקטגוריה זו.</p>
          ) : (
            <ul>
              {notes.sort((left, right) => left.title.localeCompare(right.title, "he")).map(({ slug, title, accessNotice }) => (
                <li key={slug}>
                  <a class="internal" href={resolveRelative(current, slug)}>{title}</a>
                  {id === "routes" && accessNotice && (
                    <>{" "}<svg role="img" aria-label="אזהרת מעבר" width="18" height="18"
                      viewBox="0 0 24 24" fill="none" stroke="#dc2626" stroke-width="2"
                      stroke-linecap="round" style={{ verticalAlign: "text-bottom" }}>
                      <circle cx="12" cy="12" r="10" /><path d="M12 8v4m0 4h.01" />
                    </svg></>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      ))}
    </div>
  )
}
