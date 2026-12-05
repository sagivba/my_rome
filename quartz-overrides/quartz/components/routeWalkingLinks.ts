import type { Node, Parent, Element, Text } from "hast"

export type WalkingLink = { label: string; url: string }
const children = (node: Node): Node[] =>
  "children" in node && Array.isArray(node.children) ? (node as Parent).children : []
const isElement = (node: Node): node is Element => node.type === "element"
const text = (node: Node, skipAnchor = false): string =>
  node.type === "text" ? (node as Text).value :
    skipAnchor && isElement(node) && node.tagName === "a" ? "" :
    children(node).map((child) => text(child, skipAnchor)).join("")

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

// Only links deliberately authored in the navigation section are eligible.
// Copy the exact href, including reviewed waypoints; never generate a route across a gap.
// The content review/release gate, not URL syntax, establishes whether a link is appropriate.
function reviewedWalkingAnchors(tree: Node): { link: WalkingLink; anchor: Element }[] {
  const links: { link: WalkingLink; anchor: Element }[] = []
  const seen = new Set<string>()
  let inNavigation = false
  const collect = (node: Node) => {
    if (isElement(node) && node.tagName === "a") {
      const href = node.properties?.href
      const label = text(node).trim()
      if (typeof href === "string" && label && !seen.has(href) && isReviewedWalkingUrl(href)) {
        seen.add(href)
        links.push({ link: { label, url: href }, anchor: node })
      }
    } else {
      children(node).forEach(collect)
    }
  }
  for (const node of children(tree)) {
    if (isElement(node) && (node.tagName === "h1" || node.tagName === "h2")) {
      inNavigation = node.tagName === "h2" && text(node, true).trim() === "תוואי וניווט"
    } else if (inNavigation) {
      collect(node)
    }
  }
  return links
}

export function reviewedWalkingLinks(tree: Node): WalkingLink[] {
  return reviewedWalkingAnchors(tree).map(({ link }) => link)
}

// Legacy routes have their Leaflet canvas and SVG fallback in the Markdown body.
// Style the existing reviewed links in place, below that map; do not duplicate them.
export function markLegacyWalkingButtons(tree: Node): void {
  for (const { anchor } of reviewedWalkingAnchors(tree)) {
    const original = anchor.properties.className
    const classes = Array.isArray(original) ? original : typeof original === "string" ? original.split(/\s+/) : []
    anchor.properties.className = [...new Set([...classes, "route-map__button"])]
    anchor.properties.target = "_blank"
    anchor.properties.rel = ["noopener"]
  }
}
