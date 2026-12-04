import { slugifyFilePath, type FilePath } from "../util/path"
import type { CityMapOptions, CityMapPlace } from "./cityMapData"
import locations from "./placeMapLocations.json"
import mapImages from "./romeMapImages.json"

const categories = {
  ancient: { id: "ancient", label: "רומא העתיקה", color: "#8a4938" },
  center: { id: "center", label: "מרכז רומא", color: "#315b84" },
  museums: { id: "museums", label: "מוזיאונים", color: "#68498a" },
  vatican: { id: "vatican", label: "הוותיקן וסביבתו", color: "#965222" },
  jewish: { id: "jewish", label: "הרובע היהודי", color: "#84284e" },
  appia: { id: "appia", label: "דרך אפיה", color: "#336649" },
  neighborhoods: { id: "neighborhoods", label: "שכונות נוספות", color: "#1e6b6b" },
  outside: { id: "outside", label: "סביבות רומא", color: "#5e6351" },
} as const

// Follow the vault's place folders so classification stays separate from coordinates.
const folderCategories: Record<string, keyof typeof categories> = {
  "01-Destination/ancient": "ancient",
  "01-Destination/center": "center",
  "01-Destination/museums": "museums",
  "01-Destination/vatican": "vatican",
  "01-Destination/jewish": "jewish",
  "01-Destination/appia": "appia",
  "01-Destination/north": "neighborhoods",
  "01-Destination/south": "neighborhoods",
  "01-Destination/east": "neighborhoods",
  "01-Destination/outskirts": "outside",
  "02-Day-Trips/ostia": "outside",
}

const places = new Map<CityMapPlace["slug"], CityMapPlace>()
for (const [path, { location, catalogId }] of Object.entries(locations)) {
  const slug = slugifyFilePath(path as FilePath, true)
  const folder = path.slice(0, path.lastIndexOf("/"))
  const category = categories[folderCategories[folder]]
  if (!category || places.has(slug)) throw new Error(`Invalid Rome map page: ${path}`)

  const title = path.slice(folder.length + 1).replace(/\.md$/, "").replaceAll("-", " ")
  const image = catalogId ? mapImages[catalogId as keyof typeof mapImages] : undefined
  places.set(slug, {
    slug,
    title,
    searchTerms: [title],
    category,
    latitude: location.lat,
    longitude: location.lon,
    pointType: location.kind,
    pointLabel: "נקודת ייחוס לאתר",
    ...(image ? { image } : {}),
  })
}

export const romeMap: CityMapOptions = {
  slug: slugifyFilePath("00-Index/Rome-Map.md" as FilePath, true),
  title: "רומא על המפה",
  compact: false,
  categories: Object.values(categories),
  places,
}
