import { renderCityMap } from "./cityMap"
import { renderRouteMap } from "./routeMap"

document.addEventListener("nav", () => {
  document.querySelectorAll<HTMLElement>("[data-city-map]").forEach(renderCityMap)
  document.querySelectorAll<HTMLElement>("[data-route-map]").forEach(renderRouteMap)
})
