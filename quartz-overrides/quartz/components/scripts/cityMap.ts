import {
  loadLeaflet, loadLeafletCluster, osmTiles, type Coordinate, type LeafletMap,
} from "./leaflet"

type MarkerData = { title: string; latitude: number; longitude: number; color: string }

function normalizeSearch(text: string) {
  return text.normalize("NFKD").toLowerCase()
    .replace(/[\p{M}'"׳״’“”]/gu, "")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim()
}

export async function renderCityMap(section: HTMLElement) {
  const canvas = section.querySelector<HTMLElement>("[data-map-canvas]")
  const status = section.querySelector<HTMLElement>("[data-map-status]")
  if (!canvas || !status || canvas.dataset.initialized) return
  canvas.dataset.initialized = "true"
  canvas.hidden = false

  const search = section.querySelector<HTMLInputElement>("[data-map-search]")
  const category = section.querySelector<HTMLSelectElement>("[data-map-category]")
  const count = section.querySelector<HTMLElement>("[data-map-count]")
  const rows = Array.from(section.querySelectorAll<HTMLElement>("[data-map-place]"), (element) => ({
    element,
    searchText: normalizeSearch(element.dataset.search ?? ""),
  }))
  const events = new AbortController()
  let map: LeafletMap | undefined
  let updateMarkers = () => {}

  function filterPlaces() {
    const terms = normalizeSearch(search?.value ?? "").split(" ")
    let visible = 0
    for (const { element, searchText } of rows) {
      element.hidden = Boolean(category?.value && element.dataset.category !== category.value)
        || !terms.every((term) => searchText.includes(term))
      if (!element.hidden) visible++
    }
    if (count) {
      count.textContent = visible === 0 ? "לא נמצאו מקומות" : visible === 1 ? "מקום אחד" : `${visible} מקומות`
    }
    updateMarkers()
  }

  search?.addEventListener("input", filterPlaces, { signal: events.signal })
  category?.addEventListener("change", filterPlaces, { signal: events.signal })
  const controls = section.querySelector<HTMLElement>("[data-map-controls]")
  if (controls) controls.hidden = false
  window.addCleanup(() => {
    events.abort()
    map?.remove()
    delete canvas.dataset.initialized
  })

  try {
    const leaflet = await (search ? loadLeafletCluster() : loadLeaflet())
    if (events.signal.aborted || !section.isConnected) return

    // Leaflet ignores fitBounds during a zoom animation, including a search or filter update.
    const renderedMap = leaflet.map(canvas, {
      scrollWheelZoom: false, maxZoom: 19, zoomAnimation: false,
    })
    map = renderedMap
    const markers = rows.map(({ element }) => {
      const { title, latitude, longitude, color }: MarkerData = JSON.parse(element.dataset.mapPlace!)
      const point: Coordinate = [latitude, longitude]
      const pin = document.createElement("span")
      pin.style.backgroundColor = color
      const icon = leaflet.divIcon({ className: "city-map__marker", html: pin, iconSize: [26, 26] })
      const marker = leaflet.marker(point, {
        icon, title, interactive: Boolean(search), keyboard: Boolean(search),
      })
      const details = element.querySelector<HTMLElement>(".city-map__place")
      if (search && details) marker.bindPopup(details.cloneNode(true) as HTMLElement)
      return { element, point, marker }
    })

    const tiles = osmTiles(leaflet)
    tiles.on("tileerror", () => {
      status.textContent = "מפת הרקע אינה זמינה כרגע. אפשר להשתמש בסמנים ובקישורי המקומות."
      status.hidden = false
    })
    tiles.on("load", () => {
      if (canvas.querySelector(".leaflet-tile-loaded")) status.hidden = true
    })
    tiles.addTo(renderedMap)

    if (!search) {
      const { marker, point } = markers[0]
      renderedMap.setView(point, 17)
      marker.addTo(renderedMap)
      return
    }

    renderedMap.fitBounds(markers.map(({ point }) => point), { padding: [24, 24], maxZoom: 17 })
    const cluster = leaflet.markerClusterGroup({ maxClusterRadius: 42, showCoverageOnHover: false })
    cluster.addTo(renderedMap)
    updateMarkers = () => {
      renderedMap.closePopup()
      cluster.clearLayers()
      const visible = markers.filter(({ element }) => !element.hidden)
      cluster.addLayers(visible.map(({ marker }) => marker))
      if (visible.length) {
        renderedMap.fitBounds(visible.map(({ point }) => point), {
          padding: [24, 24], maxZoom: 17, animate: false,
        })
      }
    }
    filterPlaces()

    for (const { element, marker } of markers) {
      const button = element.querySelector<HTMLButtonElement>("[data-map-show]")
      if (!button) continue
      button.hidden = false
      button.addEventListener("click", () => {
        canvas.scrollIntoView({ block: "nearest" })
        cluster.zoomToShowLayer(marker, () => {
          marker.openPopup()
          canvas.querySelector<HTMLAnchorElement>(".leaflet-popup .city-map__article")?.focus({ preventScroll: true })
        })
      }, { signal: events.signal })
    }
  } catch {
    map?.remove()
    map = undefined
    status.textContent = "המפה האינטראקטיבית אינה זמינה כרגע. אפשר להשתמש בקישורי המקומות."
    status.hidden = false
  }
}
