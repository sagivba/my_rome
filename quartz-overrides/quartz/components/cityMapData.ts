import type { FullSlug } from "../util/path"

export type CityMapCategory = { id: string; label: string; color: string }

export type CityMapPlace = {
  slug: FullSlug
  title: string
  searchTerms: string[]
  category: CityMapCategory
  latitude: number
  longitude: number
  pointType: string
  pointLabel: string
  image?: {
    path: string
    alt: string
    kind: string
    attribution: string
    sourceUrl: string
    license: string
    licenseUrl: string
  }
  entranceDescription?: string
  navigation?: { href: string; label: string }
}

export type CityMapOptions = {
  slug: FullSlug
  title: string
  compact?: boolean
  categories: readonly CityMapCategory[]
  places: ReadonlyMap<FullSlug, CityMapPlace>
}
