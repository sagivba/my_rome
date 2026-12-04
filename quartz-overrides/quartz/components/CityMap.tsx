import type { QuartzComponent, QuartzComponentConstructor } from "./types"
import { resolveRelative, type FullSlug } from "../util/path"
import type { CityMapOptions, CityMapPlace } from "./cityMapData"
import styles from "./styles/cityMap.scss"
// @ts-expect-error Quartz loads inline client scripts as strings.
import script from "./scripts/maps.inline"

function PlaceDetails({ place, pageSlug, articleHref }: { place: CityMapPlace; pageSlug: FullSlug; articleHref?: string }) {
  const { latitude, longitude, pointLabel, entranceDescription, navigation } = place
  const googleMaps = new URL("https://www.google.com/maps/search/")
  googleMaps.search = new URLSearchParams({ api: "1", query: `${latitude},${longitude}` }).toString()
  return (
    <div class="city-map__place">
      {articleHref && <a class="internal city-map__article" href={articleHref}>{place.title}</a>}
      {place.image && (
        <figure class="city-map__image">
          <img src={resolveRelative(pageSlug, place.image.path as FullSlug)} alt={place.image.alt}
            loading="lazy" decoding="async" />
          <figcaption>
            <span class="city-map__image-kind">
              {place.image.kind === "photograph" ? "תצלום"
                : place.image.kind === "diagram" ? "תרשים" : "דימוי היסטורי"}
            </span>
            <span>{place.image.attribution}</span>
            <span>
              <a href={place.image.sourceUrl} target="_blank" rel="noopener noreferrer">מקור התמונה</a>
              {" · "}
              <a href={place.image.licenseUrl} target="_blank" rel="noopener noreferrer">{place.image.license}</a>
            </span>
          </figcaption>
        </figure>
      )}
      <span class="city-map__point-label">{pointLabel}</span>
      {entranceDescription && <span class="city-map__entrance"><strong>הגעה וכניסה</strong> · {entranceDescription}</span>}
      <div class="city-map__actions">
        <a href={googleMaps.href} target="_blank" rel="noopener">הצגה ב־Google Maps</a>
        {navigation && <a href={navigation.href} target="_blank" rel="noopener">{navigation.label}</a>}
      </div>
    </div>
  )
}

export default ((options: CityMapOptions) => {
  const CityMap: QuartzComponent = ({ fileData, allFiles }) => {
    const slug = fileData.slug
    if (!slug) return null

    const fullMap = slug === options.slug
    if (!fullMap && (options.compact === false || !options.places.has(slug))) return null

    const notes = fullMap ? allFiles : [fileData]
    const places = notes.flatMap(({ slug, frontmatter }) => {
      const place = slug && options.places.get(slug)
      if (!place || !frontmatter || frontmatter.draft === true || frontmatter.draft === "true") return []
      const title = String(frontmatter.name_he ?? frontmatter.title ?? place.title)
      const searchTerms = [...place.searchTerms, frontmatter.name, frontmatter.name_local, ...(frontmatter.aliases ?? [])]
        .filter((term): term is string => typeof term === "string")
      return [{ ...place, title, searchTerms }]
    }).sort((left, right) => left.title.localeCompare(right.title, "he"))
    if (!places.length) return null

    const placeAttributes = ({ title, latitude, longitude, category, pointType, searchTerms }: CityMapPlace) => ({
      "data-map-place": JSON.stringify({ title, latitude, longitude, color: category.color }),
      "data-category": category.id,
      "data-point-type": pointType,
      "data-search": [title, ...searchTerms].join(" "),
    })

    return (
      <section class={fullMap ? "city-map" : "city-map city-map--compact"} data-city-map dir="rtl"
        aria-label={fullMap ? options.title : "מיקום על המפה"}>
        {!fullMap && <h2>מיקום על המפה</h2>}
        {fullMap && (
          <div class="city-map__controls" data-map-controls hidden>
            <label>
              חיפוש מקום
              <input type="search" data-map-search />
            </label>
            <label>
              סינון לפי קטגוריה
              <select data-map-category>
                <option value="">כל הקטגוריות</option>
                {options.categories.map(({ id, label }) => <option value={id}>{label}</option>)}
              </select>
            </label>
          </div>
        )}
        {fullMap && (
          <ul class="city-map__legend" aria-label="מקרא סמנים">
            {options.categories.map(({ label, color }) => (
              <li><span aria-hidden="true" style={{ backgroundColor: color }} />{label}</li>
            ))}
          </ul>
        )}
        <div class="city-map__canvas" data-map-canvas role="region" hidden
          aria-label={fullMap ? options.title : places[0].title}>
          <p class="city-map__status" data-map-status role="status">המפה האינטראקטיבית נטענת.</p>
        </div>
        {fullMap ? (
          <>
            <p class="city-map__count" data-map-count role="status">{places.length} מקומות</p>
            <ul class="city-map__results" data-map-results aria-label="מקומות במפה">
              {places.map((place) => (
                <li {...placeAttributes(place)}>
                  <PlaceDetails place={place} pageSlug={slug} articleHref={resolveRelative(slug, place.slug)} />
                  <button type="button" data-map-show aria-label={`הצגת ${place.title} במפה`} hidden>הצגה על המפה</button>
                </li>
              ))}
            </ul>
          </>
        ) : (
          <div {...placeAttributes(places[0])}><PlaceDetails place={places[0]} pageSlug={slug} /></div>
        )}
      </section>
    )
  }

  CityMap.css = styles
  CityMap.afterDOMLoaded = script
  return CityMap
}) satisfies QuartzComponentConstructor<CityMapOptions>
