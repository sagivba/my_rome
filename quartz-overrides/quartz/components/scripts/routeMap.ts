import { loadLeaflet, osmTiles, type Coordinate, type LeafletMap } from "./leaflet"

type RouteStop = { lat: number; lon: number; label: string }
export type RouteSegment = { points: Coordinate[]; advisory?: boolean }

export async function renderRouteMap(section: HTMLElement) {
  const canvas = section.querySelector<HTMLElement>(".route-map__canvas")
  const status = section.querySelector<HTMLElement>(".route-map__status")
  const fallback = section.querySelector("[data-route-map-fallback]")
  if (!canvas || !status || canvas.dataset.mapInitialized) return
  canvas.dataset.mapInitialized = "true"

  const showFailure = () => {
    status.textContent = fallback
      ? "מפת הרקע אינה זמינה כרגע. אפשר להשתמש בתרשים וברשימת התחנות."
      : "מפת הרקע אינה זמינה כרגע. אפשר להשתמש ברשימת התחנות."
    status.hidden = false
    fallback?.removeAttribute("hidden")
  }
  let map: LeafletMap | undefined
  let active = true
  window.addCleanup(() => {
    active = false
    map?.remove()
    delete canvas.dataset.mapInitialized
  })

  try {
    const stops: RouteStop[] = JSON.parse(canvas.dataset.stops ?? "[]")
    const segments: RouteSegment[] = JSON.parse(canvas.dataset.segments ?? "[]")
    const leaflet = await loadLeaflet()
    if (!active || !section.isConnected) return

    canvas.hidden = false
    const renderedMap = leaflet.map(canvas, { scrollWheelZoom: false })
    map = renderedMap
    const tiles = osmTiles(leaflet)
    tiles.on("tileerror", showFailure)
    tiles.on("load", () => {
      if (!canvas.querySelector(".leaflet-tile-loaded")) return
      status.hidden = true
      fallback?.setAttribute("hidden", "")
    })
    tiles.addTo(renderedMap)

    const points: Coordinate[] = stops.map(({ lat, lon }) => [lat, lon])
    const color = getComputedStyle(canvas).getPropertyValue("--secondary").trim()
    for (const segment of segments) {
      leaflet.polyline(segment.points, { color, dashArray: segment.advisory ? "5 7" : undefined })
        .addTo(renderedMap)
    }
    stops.forEach(({ label }, index) => {
      const number = document.createElement("span")
      number.textContent = String(index + 1)
      const icon = leaflet.divIcon({ className: "route-map__marker", html: number, iconSize: [26, 26] })
      leaflet.marker(points[index], { icon, title: `${index + 1}. ${label}` }).addTo(renderedMap)
    })
    renderedMap.fitBounds([...segments.flatMap(({ points }) => points), ...points], {
      padding: [18, 18], maxZoom: 17,
    })
  } catch {
    map?.remove()
    map = undefined
    canvas.hidden = true
    showFailure()
  }
}
