import { QuartzComponent, QuartzComponentConstructor, QuartzComponentProps } from "./types"
import style from "./styles/routeMap.scss"
import { FilePath, resolveRelative, slugifyFilePath } from "../util/path"
import type { RouteSegment } from "./scripts/routeMap"
import { reviewedWalkingLinks } from "./routeWalkingLinks"

type MapStop = { page?: string; label: string; lat: number; lon: number }
type RouteMapData = { stops?: MapStop[]; segments?: RouteSegment[]; verified?: string | boolean; source?: string }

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
  const stops = map?.stops?.filter((stop) => stop.label && Number.isFinite(stop.lat) && Number.isFinite(stop.lon))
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
  const measured = map?.segments ?? []
  const hasAdvisory = measured.some(({ advisory }) => advisory)

  const segments: MapStop[][] = []
  const automaticNavigation = verified !== false && !hasAdvisory && !fileData.frontmatter?.route_access_notice
  const reviewedLinks = automaticNavigation ? [] : reviewedWalkingLinks(fileData.frontmatter?.route_reviewed_walking_links)
  if (automaticNavigation) {
    for (let start = 0; start < stops.length - 1; start += 4) {
      segments.push(stops.slice(start, start + 5))
    }
  }

  return (
    <section class="route-map" data-route-map="" aria-labelledby="route-map-title">
      <h2 id="route-map-title">מסלול וניווט</h2>
      {hasAdvisory && <p>הקו המקווקו מסמן מקטע שבדיקת המעבר בו טרם הושלמה.</p>}
      {!measured.length && <p>המפה מציגה את מיקומי התחנות.</p>}
      <div class="route-map__canvas" role="region" aria-label="מפה אינטראקטיבית של תחנות המסלול" hidden
        data-stops={JSON.stringify(stops.map(({ lat, lon, label }) => ({ lat, lon, label })))}
        data-segments={JSON.stringify(measured)} />
      <p class="route-map__status" role="status" hidden />
      <ol class="route-map__legend">
        {stops.map((stop) => {
          const href = stop.page ? pageHref(stop.page) : undefined
          return <li>{href ? <a href={href} class="internal">{stop.label}</a> : stop.label}</li>
        })}
      </ol>
      {reviewedLinks.length > 0 && <p class="route-map__note">מקטעי הליכה זמינים ב-Google Maps. אין ניווט רציף דרך המקטע שבבדיקה.</p>}
      <div class="route-map__actions">
        {reviewedLinks.map(({ url, label }) => (
          <a class="route-map__button" href={url} target="_blank" rel="noopener">{label}</a>
        ))}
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
