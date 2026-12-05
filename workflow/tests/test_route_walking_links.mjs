import test from "node:test"
import assert from "node:assert/strict"
import { reviewedWalkingLinks, isReviewedWalkingUrl, googleStopLocationUrl, canUseAutomaticWalking } from "../../quartz-overrides/quartz/components/routeWalkingLinks.ts"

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


test("every valid station has a Google Maps location search, not directions", () => {
  const url = new URL(googleStopLocationUrl(41.9059366, 12.4823232))
  assert.equal(url.origin, "https://www.google.com")
  assert.equal(url.pathname, "/maps/search/")
  assert.equal(url.searchParams.get("api"), "1")
  assert.equal(url.searchParams.get("query"), "41.9059366,12.4823232")
  assert.deepEqual([...url.searchParams.keys()], ["api", "query"])
  assert.equal(isReviewedWalkingUrl(url.href), false)
  for (const [lat, lon] of [[91, 12], [41, 181], [NaN, 12], [41, Infinity], ["41", 12], [null, 12]]) {
    assert.equal(googleStopLocationUrl(lat, lon), undefined)
  }
  assert.ok(googleStopLocationUrl(-90, -180))
})
test("automatic walking requires explicit verification and no access gap or notice", () => {
  for (const verified of [false, undefined, null, "", "false", "unknown", "2026-02-30"]) {
    assert.equal(canUseAutomaticWalking(verified, false, false), false)
  }
  for (const verified of [true, "2026-12-05"]) {
    assert.equal(canUseAutomaticWalking(verified, false, false), true)
    assert.equal(canUseAutomaticWalking(verified, true, false), false)
    assert.equal(canUseAutomaticWalking(verified, false, true), false)
  }
})
