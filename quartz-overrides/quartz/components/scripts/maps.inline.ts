import { renderCityMap } from "./cityMap"

document.addEventListener("nav", () => {
  document.querySelectorAll<HTMLElement>("[data-city-map]").forEach(renderCityMap)
})
