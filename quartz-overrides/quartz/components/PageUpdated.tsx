import { QuartzComponent, QuartzComponentConstructor } from "./types"
import { pageUpdates } from "../util/generatedPageUpdates"

const formatDate = new Intl.DateTimeFormat("he-IL", {
  day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
})

const PageUpdated: QuartzComponent = ({ fileData }) => {
  const sourcePath = fileData.relativePath?.replaceAll("\\", "/")
  const date = sourcePath ? pageUpdates[sourcePath] : undefined
  if (!date) return null
  return (
    <p class="page-updated">
      עודכן לאחרונה: <time dateTime={date}>{formatDate.format(new Date(date + "T00:00:00Z"))}</time>
    </p>
  )
}
PageUpdated.css = ".page-updated { color: var(--gray); font-size: .875rem; margin: 2rem 0 1rem; }"
export default (() => PageUpdated) satisfies QuartzComponentConstructor
