export type Coordinate = [number, number]

export type LeafletMap = {
  remove(): void
  closePopup(): void
  setView(point: Coordinate, zoom: number): void
  fitBounds(points: Coordinate[], options: { padding: Coordinate; maxZoom: number; animate?: boolean }): void
}

type LeafletLayer = { addTo(map: LeafletMap): void }
type LeafletMarker = LeafletLayer & {
  bindPopup(content: HTMLElement): LeafletMarker
  openPopup(): void
}
type LeafletCluster = LeafletLayer & {
  clearLayers(): void
  addLayers(markers: LeafletMarker[]): void
  zoomToShowLayer(marker: LeafletMarker, callback: () => void): void
}

type Leaflet = {
  map(node: HTMLElement, options: { scrollWheelZoom: boolean; maxZoom?: number; zoomAnimation?: boolean }): LeafletMap
  tileLayer(url: string, options: { attribution: string; maxZoom: number }): LeafletLayer & {
    on(event: string, listener: () => void): void
  }
  divIcon(options: { className: string; html: HTMLElement; iconSize: Coordinate }): unknown
  marker(point: Coordinate, options: {
    icon: unknown
    title: string
    interactive?: boolean
    keyboard?: boolean
  }): LeafletMarker
  polyline(points: Coordinate[], options: { color: string; dashArray?: string }): LeafletLayer
  markerClusterGroup(options: { maxClusterRadius: number; showCoverageOnHover: boolean }): LeafletCluster
}

const leafletBase = "https://unpkg.com/leaflet@1.9.4/dist/"
const clusterBase = "https://unpkg.com/leaflet.markercluster@1.5.3/dist/"
let leafletReady: Promise<Leaflet> | undefined
let clusterReady: Promise<Leaflet> | undefined

function stylesheet(href: string, integrity: string) {
  const element = document.createElement("link")
  element.rel = "stylesheet"
  element.href = href
  element.integrity = integrity
  return element
}

function script(src: string, integrity: string) {
  const element = document.createElement("script")
  element.src = src
  element.integrity = integrity
  return element
}

async function loadResources(resources: (HTMLLinkElement | HTMLScriptElement)[]) {
  try {
    await Promise.all(resources.map((resource) => new Promise<void>((resolve, reject) => {
      resource.crossOrigin = "anonymous"
      resource.dataset.persist = ""
      resource.addEventListener("load", () => resolve(), { once: true })
      resource.addEventListener("error", reject, { once: true })
      document.head.append(resource)
    })))
  } catch (error) {
    resources.forEach((resource) => resource.remove())
    throw error
  }
}

export function loadLeaflet(): Promise<Leaflet> {
  return leafletReady ??= loadResources([
    stylesheet(leafletBase + "leaflet.css", "sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY="),
    script(leafletBase + "leaflet.js", "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="),
  ]).then(() => {
    const leaflet = (window as Window & { L?: Leaflet }).L
    if (!leaflet) throw new Error("Leaflet did not load")
    return leaflet
  }).catch((error) => {
    leafletReady = undefined
    throw error
  })
}

export function loadLeafletCluster(): Promise<Leaflet> {
  return clusterReady ??= loadLeaflet().then(async (leaflet) => {
    await loadResources([
      stylesheet(clusterBase + "MarkerCluster.css", "sha256-YU3qCpj/P06tdPBJGPax0bm6Q1wltfwjsho5TR4+TYc="),
      stylesheet(clusterBase + "MarkerCluster.Default.css", "sha256-YSWCMtmNZNwqex4CEw1nQhvFub2lmU7vcCKP+XVwwXA="),
      script(clusterBase + "leaflet.markercluster.js", "sha256-Hk4dIpcqOSb0hZjgyvFOP+cEmDXUKKNE/tT542ZbNQg="),
    ])
    return leaflet
  }).catch((error) => {
    clusterReady = undefined
    throw error
  })
}

export function osmTiles(leaflet: Leaflet) {
  return leaflet.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    maxZoom: 19,
  })
}
