import test from "node:test"
import assert from "node:assert/strict"
import { reviewedWalkingLinks, isReviewedWalkingUrl } from "../../quartz-overrides/quartz/components/routeWalkingLinks.ts"

const prefix = "https://www.google.com/maps/dir/?api=1&origin=41.9%2C12.4&destination=41.91%2C12.5&travelmode=walking"
const first = prefix + "&waypoints=41.905%2C12.45"
const second = prefix.replace("41.9%2C12.4", "41.92%2C12.6")
test("generated metadata preserves labels, exact URLs, and order; rejects duplicates", () => {
  const links = [{ label: "חלק ראשון", url: first }, { label: "חלק שני", url: second }]
  assert.deepEqual(reviewedWalkingLinks([...links, links[0], { label: "bad", url: "https://maps.app.goo.gl/x" }, null]), links)
  assert.deepEqual(reviewedWalkingLinks(undefined), [])
  assert.deepEqual(reviewedWalkingLinks({}), [])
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
