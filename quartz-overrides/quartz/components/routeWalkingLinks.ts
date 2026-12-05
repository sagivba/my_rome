export type WalkingLink = { label: string; url: string }
function isCoordinate(value: string | null): boolean {
  if (!value || !/^-?\d+(?:\.\d+)?,-?\d+(?:\.\d+)?$/.test(value)) return false
  const [lat, lon] = value.split(",").map(Number)
  return Number.isFinite(lat) && Number.isFinite(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180
}

export function isReviewedWalkingUrl(href: string): boolean {
  if (!href.startsWith("https://www.google.com/maps/dir/?")) return false
  try {
    const url = new URL(href)
    if (url.protocol !== "https:" || url.host !== "www.google.com" ||
        url.pathname !== "/maps/dir/" || url.username || url.password || url.hash) return false
    const p = url.searchParams
    const allowed = new Set(["api", "origin", "destination", "travelmode", "waypoints"])
    if ([...p.keys()].some((key) => !allowed.has(key) || p.getAll(key).length !== 1)) return false
    if (p.get("api") !== "1" || p.get("travelmode") !== "walking" ||
        !isCoordinate(p.get("origin")) || !isCoordinate(p.get("destination"))) return false
    if (p.has("waypoints")) {
      const waypoints = p.get("waypoints")!.split("|")
      if (waypoints.length > 3 || !waypoints.every(isCoordinate)) return false
    }
    return true
  } catch {
    return false
  }
}

// Only generated metadata from the source staging step is eligible.
export function reviewedWalkingLinks(value: unknown): WalkingLink[] {
  if (!Array.isArray(value)) return []
  const seen = new Set<string>()
  return value.flatMap((link) => {
    if (!link || typeof link.label !== "string" || !link.label.trim() ||
        typeof link.url !== "string" || !isReviewedWalkingUrl(link.url) ||
        seen.has(link.url)) return []
    seen.add(link.url)
    return [{ label: link.label, url: link.url }]
  })
}
