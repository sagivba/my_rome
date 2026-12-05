import test from "node:test"
import assert from "node:assert/strict"
import { reviewedWalkingLinks, isReviewedWalkingUrl, markLegacyWalkingButtons } from "../../quartz-overrides/quartz/components/routeWalkingLinks.ts"

const text = (value) => ({ type: "text", value })
const el = (tagName, children = [], properties = {}) => ({ type: "element", tagName, properties, children })
const anchor = (href, label = "הליכה") => el("a", [text(label)], { href })
const root = (...children) => ({ type: "root", children })
const heading = (label) => el("h2", [text(label), anchor("#anchor", "#")])
const prefix = "https://www.google.com/maps/dir/?api=1&origin=41.9%2C12.4&destination=41.91%2C12.5&travelmode=walking"
const first = prefix + "&waypoints=41.905%2C12.45"
const second = prefix.replace("41.9%2C12.4", "41.92%2C12.6")
test("copy only explicitly authored links in navigation section, in order, preserving exact waypoints", () => {
  const tree = root(el("p", [anchor(prefix)]), heading("תוואי וניווט"),
    el("h3", [text("הליכה")]), el("ul", [el("li", [anchor(first, "חלק ראשון")]), el("li", [anchor(second, "חלק שני")]), el("li", [anchor(first)])]),
    heading("מקורות"), el("p", [anchor(prefix)]))
  assert.deepEqual(reviewedWalkingLinks(tree), [{ label: "חלק ראשון", url: first }, { label: "חלק שני", url: second }])
})
test("missing explicit section or no approved walking link fails closed", () => {
  assert.deepEqual(reviewedWalkingLinks(root(heading("מקורות"), anchor(first))), [])
  assert.deepEqual(reviewedWalkingLinks(root(heading("תוואי וניווט"), anchor("https://maps.app.goo.gl/x"))), [])
})
test("only exact HTTPS Google walking URLs with coordinate endpoints and at most three waypoints", () => {
  assert.equal(isReviewedWalkingUrl(first), true)
  assert.equal(isReviewedWalkingUrl(prefix + "&waypoints=1%2C2%7C3%2C4%7C5%2C6"), true)
  for (const url of [
    prefix.replace("walking", "driving"), prefix.replace("www.google.com", "www.google.com.evil.example"),
    prefix.replace("https:", "http:"), prefix.replace("41.9%2C12.4", "91%2C12.4"),
    prefix.replace("41.9%2C12.4", "Some+Place"), prefix + "&origin=1%2C2",
    prefix + "&waypoints=1%2C2%7C3%2C4%7C5%2C6%7C7%2C8", prefix + "&waypoints=",
    prefix + "&extra=1", prefix + "#fragment", prefix.replace("api=1", "api=0"),
  ]) assert.equal(isReviewedWalkingUrl(url), false, url)
})

test("legacy route buttons preserve original links, labels and classes; ignore unrelated links", () => {
  const outside = anchor(first)
  const approved = anchor(second, "חלק שני")
  approved.properties.className = ["external"]
  const invalid = anchor(prefix.replace("walking", "driving"))
  const tree = root(outside, heading("תוואי וניווט"), el("div", []),
    el("ul", [el("li", [approved]), el("li", [invalid])]), heading("מקורות"))
  markLegacyWalkingButtons(tree)
  markLegacyWalkingButtons(tree)
  assert.deepEqual(approved.properties, {
    href: second, className: ["external", "route-map__button"], target: "_blank", rel: ["noopener"],
  })
  assert.equal(outside.properties.className, undefined)
  assert.equal(invalid.properties.className, undefined)
  assert.equal(approved.children[0].value, "חלק שני")
})
