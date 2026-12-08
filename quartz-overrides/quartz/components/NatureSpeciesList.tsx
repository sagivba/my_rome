import type { QuartzPluginData } from "../plugins/vfile"
import { resolveRelative } from "../util/path"
import type { FullSlug } from "../util/path"

type NatureCategory = "plants" | "birds" | "animals" | "insects"
const categories: ReadonlyMap<string, NatureCategory> = new Map([
  ["60-nature/plants", "plants"],
  ["60-nature/birds", "birds"],
  ["60-nature/animals", "animals"],
  ["60-nature/insects", "insects"],
])

export function natureCategory(slug: FullSlug) {
  return categories.get(slug)
}

type Props = {
  current: FullSlug
  allFiles: QuartzPluginData[]
  category: NatureCategory
}

export function NatureSpeciesList({ current, allFiles, category }: Props) {
  const names = new Intl.Collator("he")
  const species = allFiles.flatMap(({ slug, frontmatter }) => {
    if (!slug?.startsWith("60-nature/nature/") || frontmatter?.draft === true || frontmatter?.type !== "species") {
      return []
    }
    const group = frontmatter.species_group
    const belongs = category === "animals"
      ? typeof group === "string" && group !== "plants" && group !== "birds" && group !== "insects"
      : group === category
    return belongs ? [{ slug, name: frontmatter.title ?? slug }] : []
  }).sort((a, b) => names.compare(a.name, b.name))

  return (
    <section aria-label="ערכי מינים">
      {species.length ? (
        <ul>
          {species.map(({ slug, name }) => (
            <li key={slug}><a class="internal" href={resolveRelative(current, slug)}>{name}</a></li>
          ))}
        </ul>
      ) : <p>עדיין אין ערכים שפורסמו בקבוצה זו.</p>}
    </section>
  )
}
