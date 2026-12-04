import type { QuartzComponent, QuartzComponentConstructor } from "./types"
import rawLocations from "./placeMapLocations.json"
import style from "./styles/placeMapLinks.scss"

type Point = { lat: number; lon: number }
type PlaceLocation = { location: Point; navigation?: Point }

const locations: ReadonlyMap<string, PlaceLocation> = new Map(Object.entries(rawLocations))

const coordinates = ({ lat, lon }: Point) => `${lat},${lon}`

const PlaceMapLinks: QuartzComponent = ({ fileData }) => {
  const place = locations.get(fileData.relativePath ?? "")
  if (!place) return null

  const map = new URLSearchParams({ api: "1", query: coordinates(place.location) })
  const walking = new URLSearchParams({
    api: "1",
    destination: coordinates(place.navigation ?? place.location),
    travelmode: "walking",
    dir_action: "navigate",
  })

  return (
    <div class="place-map-links" dir="rtl" role="group" aria-label="מפה וניווט">
      <a href={`https://www.google.com/maps/search/?${map}`}>
        <span>הצגה ב־<bdi>Google Maps</bdi></span>
      </a>
      <a href={`https://www.google.com/maps/dir/?${walking}`} aria-label="ניווט רגלי ב־Google Maps">
        ניווט רגלי
      </a>
    </div>
  )
}

PlaceMapLinks.css = style
export default (() => PlaceMapLinks) satisfies QuartzComponentConstructor
