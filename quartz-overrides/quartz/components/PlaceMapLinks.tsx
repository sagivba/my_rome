import type { QuartzComponent, QuartzComponentConstructor } from "./types"
import rawLocations from "./placeMapLocations.json"
import style from "./styles/placeMapLinks.scss"

type Point = { lat: number; lon: number }
type PlaceLocation = {
  location: Point
  navigation?: Point & { kind: string }
  walkingClosureSource?: string
  visitNotice?: string
}

const locations: ReadonlyMap<string, PlaceLocation> = new Map(Object.entries(rawLocations))

const coordinates = ({ lat, lon }: Point) => `${lat},${lon}`

const PlaceMapLinks: QuartzComponent = ({ fileData }) => {
  const place = locations.get(fileData.relativePath ?? "")
  if (!place) return null

  const map = new URLSearchParams({ api: "1", query: coordinates(place.location) })
  const walking = place.walkingClosureSource ? null : new URLSearchParams({
    api: "1",
    destination: coordinates(place.navigation ?? place.location),
    travelmode: "walking",
    dir_action: "navigate",
  })

  const walkingLabel = place.navigation?.kind === "entrance"
    ? "ניווט רגלי לכניסה המאומתת"
    : place.navigation
      ? "ניווט רגלי לנקודת הגישה"
      : "ניווט רגלי לנקודת הייחוס"

  return (
    <>
      {place.visitNotice && place.walkingClosureSource && (
        <aside class="place-access-notice" dir="rtl" aria-label="מידע על ביקור">
          <strong>{place.visitNotice}</strong>{" "}
          <a href={place.walkingClosureSource}>הודעת המוזיאון</a>
        </aside>
      )}
      <div class="place-map-links" dir="rtl" role="group" aria-label={walking ? "מפה וניווט" : "מפה"}>
        <a href={`https://www.google.com/maps/search/?${map}`}>
          <span>הצגה ב־<bdi>Google Maps</bdi></span>
        </a>
        {walking && (
          <a href={`https://www.google.com/maps/dir/?${walking}`} aria-label={`${walkingLabel} ב־Google Maps`}>
            {walkingLabel}
          </a>
        )}
      </div>
    </>
  )
}

PlaceMapLinks.css = style
export default (() => PlaceMapLinks) satisfies QuartzComponentConstructor
