import { QuartzComponent, QuartzComponentConstructor, QuartzComponentProps } from "./types"
import style from "./styles/routeMap.scss"
import { FilePath, resolveRelative, slugifyFilePath } from "../util/path"

type MapStop = { page: string; label: string; lat: number; lon: number }
type RouteMapData = { stops?: MapStop[]; verified?: string | boolean; source?: string }

const googleDirectionsUrl = (stops: MapStop[]) => {
  const params = new URLSearchParams({
    api: "1",
    origin: `${stops[0].lat},${stops[0].lon}`,
    destination: `${stops.at(-1)!.lat},${stops.at(-1)!.lon}`,
    travelmode: "walking",
  })
  if (stops.length > 2) {
    params.set("waypoints", stops.slice(1, -1).map(({ lat, lon }) => `${lat},${lon}`).join("|"))
  }
  return `https://www.google.com/maps/dir/?${params}`
}

const RouteMap: QuartzComponent = ({ fileData, allFiles }: QuartzComponentProps) => {
  const map = fileData.frontmatter?.route_map as RouteMapData | undefined
  const stops = map?.stops?.filter((stop) => stop.page && stop.label && Number.isFinite(stop.lat) && Number.isFinite(stop.lon))
  if (!stops || stops.length < 2) return null

  const slugs = allFiles.flatMap(({ slug }) => (slug ? [slug] : []))
  const pageHref = (page: string) => {
    const target = slugifyFilePath(page as FilePath)
    const matches = slugs.includes(target) || target.includes("/")
      ? slugs.filter((slug) => slug === target)
      : slugs.filter((slug) => slug.split("/").at(-1) === target)
    return matches.length === 1 && fileData.slug ? resolveRelative(fileData.slug, matches[0]) : undefined
  }
  const source = map?.source
  const verified = map?.verified

  const segments: MapStop[][] = []
  for (let start = 0; start < stops.length - 1; start += 4) {
    segments.push(stops.slice(start, Math.min(start + 5, stops.length)))
  }

  return (
    <section class="route-map" aria-labelledby="route-map-title">
      <h2 id="route-map-title">מסלול וניווט</h2>
      <ol class="route-map__legend">
        {stops.map((stop) => {
          const href = pageHref(stop.page)
          return <li>{href ? <a href={href} class="internal">{stop.label}</a> : stop.label}</li>
        })}
      </ol>
      <div class="route-map__actions">
        {segments.map((segment, index) => (
          <a class="route-map__button" href={googleDirectionsUrl(segment)} target="_blank" rel="noopener">
            {segments.length === 1 ? "פתיחת המסלול ב-Google Maps" : `פתיחת חלק ${index + 1} ב-Google Maps`}
          </a>
        ))}
      </div>
      {segments.length > 1 && <p class="route-map__note">המסלול פוצל כדי לשמור את כל תחנות הביניים גם בטלפון.</p>}
      {source && (
        <p class="route-map__source">
          {verified
            ? `נקודות המסלול אומתו${typeof verified === "string" ? ` ב-${verified}` : ""}: `
            : "מקור נקודות המסלול: "}
          {/^https?:\/\//i.test(source) ? <a href={source}>מקור מפה</a> : source}
        </p>
      )}
    </section>
  )
}
RouteMap.css = style
export default (() => RouteMap) satisfies QuartzComponentConstructor
