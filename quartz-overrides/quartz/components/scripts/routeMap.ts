import { loadLeaflet, osmTiles, type Coordinate, type LeafletMap } from "./leaflet"

type RouteStop = { lat: number; lon: number; label: string }

export async function renderRouteMap(section: HTMLElement) {
  const canvas = section.querySelector<HTMLElement>(".route-map__canvas")
  const status = section.querySelector<HTMLElement>(".route-map__status")
  const fallback = section.querySelector<SVGElement>("[data-route-map-fallback]")
  if (!canvas || !status || canvas.dataset.mapInitialized) return
  canvas.dataset.mapInitialized = "true"

  const showFailure = () => {
    status.textContent = "מפת הרקע אינה זמינה כרגע. אפשר להשתמש בתרשים וברשימת התחנות."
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
    const path: Coordinate[] = JSON.parse(canvas.dataset.path ?? "[]")
    const advisory: [number, number] | undefined = canvas.dataset.advisory
      ? JSON.parse(canvas.dataset.advisory) : undefined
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
    if (advisory) {
      const [start, end] = advisory
      leaflet.polyline(path.slice(0, start + 1), { color }).addTo(renderedMap)
      leaflet.polyline(path.slice(start, end + 1), { color, dashArray: "5 7" }).addTo(renderedMap)
      leaflet.polyline(path.slice(end), { color }).addTo(renderedMap)
    } else {
      const measured = path.length >= 2
      leaflet.polyline(measured ? path : points, { color, dashArray: measured ? undefined : "5 7" })
        .addTo(renderedMap)
    }
    stops.forEach(({ label }, index) => {
      const number = document.createElement("span")
      number.textContent = String(index + 1)
      const icon = leaflet.divIcon({ className: "route-map__marker", html: number, iconSize: [26, 26] })
      leaflet.marker(points[index], { icon, title: `${index + 1}. ${label}` }).addTo(renderedMap)
    })
    renderedMap.fitBounds([...path, ...points], { padding: [18, 18], maxZoom: 17 })
  } catch {
    map?.remove()
    map = undefined
    canvas.hidden = true
    showFailure()
  }
}
