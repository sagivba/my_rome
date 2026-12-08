import { h } from "preact"
import CityMap from "./quartz/components/CityMap"
import { romeMap } from "./quartz/components/romeMap"
import PlaceMapLinks from "./quartz/components/PlaceMapLinks"
import { Explorer } from "@quartz-community/explorer/components"
import { componentRegistry } from "./quartz/components/registry"
import { loadQuartzConfig, loadQuartzLayout } from "./quartz/plugins/loader/config-loader"
import { FilePath, joinSegments, pathToRoot, slugifyFilePath } from "./quartz/util/path"
import PrimaryNavigation from "./quartz/components/PrimaryNavigation"
import RouteMap from "./quartz/components/RouteMap"
import VisitStatus from "./quartz/components/VisitStatus"
import { SuppressDuplicateTitle } from "./quartz/plugins/transformers/suppressDuplicateTitle"
import IdentityHome from "./quartz/components/IdentityHome"
import SiteBrand from "./quartz/components/SiteBrand"
import PageUpdated from "./quartz/components/PageUpdated"
import { siteIdentity } from "./quartz/util/siteIdentity"

// Use one timestamp for all pages rendered in the published build.
const builtAt = new Date()
const publicationDate = new Intl.DateTimeFormat("he-IL", {
  timeZone: "Asia/Jerusalem",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
}).format(builtAt)

componentRegistry.setOptionOverrides("@quartz-community/footer", {
  message: `<span dir="rtl">פרסום האתר האחרון: <time dir="ltr" datetime="${builtAt.toISOString()}">${publicationDate}</time> (שעון ישראל)</span>`,
})

const config = await loadQuartzConfig({
  pageTitle: siteIdentity.siteTitle,
  pageTitleSuffix: siteIdentity.branding.titleSuffix ?? "",
  baseUrl: process.env.QUARTZ_BASE_URL ?? siteIdentity.baseUrl,
})
config.plugins.transformers.splice(1, 0, SuppressDuplicateTitle())

const homeScreenResources = [
  { rel: "manifest", file: "rome.webmanifest" },
  { rel: "apple-touch-icon", sizes: "180x180", file: "apple-touch-icon.png" },
  { rel: "icon", type: "image/png", sizes: "192x192", file: "rome-app-icon-192.png" },
  { rel: "icon", type: "image/png", sizes: "512x512", file: "rome-app-icon-512.png" },
]
config.plugins.transformers.push({
  name: "RomeHomeScreenIcons",
  externalResources: ({ cfg }) => ({
    additionalHead: homeScreenResources.map(({ file, ...attributes }) => (page) => {
      const root = page.slug === "404" ? new URL(`https://${cfg.configuration.baseUrl}`).pathname : pathToRoot(page.slug!)
      return h("link", { ...attributes, href: joinSegments(root, "static", file) })
    }),
  }),
})

const baseLayout = await loadQuartzLayout()
const beforeBody = baseLayout.defaults.beforeBody ?? []
const { components, home, branding } = siteIdentity
const titleEnd = components.breadcrumbs ? 2 : 1
const hasPrimaryNavigation = components.navigation && siteIdentity.navigation.length > 0
const left = (baseLayout.defaults.left ?? []).map((component, index) =>
  index === 0 && branding.logo ? SiteBrand : component
)

const contentPage = config.plugins.pageTypes?.find(({ name }) => name === "ContentPage")
if (!contentPage) throw new Error("Site identity requires the Quartz content page plugin")
const contentBody = contentPage.body
contentPage.body = () => IdentityHome(contentBody(undefined))

if (home.sections.some((section) => section !== "content")) {
  config.plugins.transformers.splice(1, 0, {
    name: "IdentityHomeTitle",
    markdownPlugins: () => [() => (_tree, file) => {
      if (file.data.slug === "index" && file.data.frontmatter) {
        file.data.frontmatter.title = siteIdentity.siteTitle
      }
    }],
  })
}

// Quartz serializes these callbacks for use in the browser, where imports are unavailable.
const hiddenSlugs = ["tags", ...siteIdentity.hiddenTopLevel.map((path) =>
  slugifyFilePath(path as FilePath, true)
)]
const explorerFolderLabels = {
  "00-index/index": "מפת האתר",
  "01-destination/index": "מקומות ואתרים",
  "02-day-trips/index": "טיולי יום",
  "60-nature/index": "טבע",
  "70-people/index": "אנשים",
  "80-routes/index": "מסלולי הליכה",
  "01-destination/ancient/index": "רומא העתיקה",
  "01-destination/appia/index": "ויה אפיה וסביבתה",
  "01-destination/center/index": "מרכז רומא",
  "01-destination/east/index": "מזרח רומא",
  "01-destination/engineering/index": "הנדסה ותשתיות",
  "01-destination/folklore/index": "מיתולוגיה ופולקלור",
  "01-destination/jewish/index": "הרובע היהודי",
  "01-destination/jewish_history/index": "תולדות יהודי רומא",
  "01-destination/museums/index": "מוזיאונים",
  "01-destination/nature/index": "טבע ונוף",
  "01-destination/north/index": "צפון רומא",
  "01-destination/outskirts/index": "פאתי רומא",
  "01-destination/practical/index": "מידע מעשי",
  "01-destination/south/index": "דרום רומא",
  "01-destination/vatican/index": "הוותיקן וסביבתו",
  "01-destination/west/index": "מערב רומא",
  "02-day-trips/ostia/index": "אוסטיה אנטיקה",
  "02-day-trips/regional/index": "יעדים בסביבות רומא",
  "60-nature/nature/index": "חי וצומח",
  "70-people/people/index": "אישים",
  "80-routes/routes/index": "מדריכי הליכה",
}

const explorer = Explorer({
  title: siteIdentity.explorerTitle,
  order: ["filter", "sort", "map"],
  mapFn: new Function("node", `
    const label = ${JSON.stringify(explorerFolderLabels)}[node.slug]
    if (node.isFolder && label) node.displayName = label
    return node
  `) as (node: { slug: string; isFolder: boolean; displayName: string }) => void,
  filterFn: new Function("node", `return !${JSON.stringify(hiddenSlugs)}.includes(node.slugSegment)`) as (
    node: { slugSegment?: string },
  ) => boolean,
})

export const layout = await loadQuartzLayout({
  defaults: {
    afterBody: [...(baseLayout.defaults.afterBody ?? []), PageUpdated()],
    header: hasPrimaryNavigation ? [PrimaryNavigation()] : [],
    left: [
      ...left.slice(0, 1),
      ...(hasPrimaryNavigation ? [PrimaryNavigation({ mobile: true })] : []),
      ...left.slice(1),
      ...(components.explorer ? [explorer] : []),
    ],
    beforeBody: [
      ...beforeBody.slice(0, titleEnd),
      ...(components.visitStatus ? [VisitStatus()] : []),
      PlaceMapLinks(),
      ...beforeBody.slice(titleEnd),
      ...(components.routeMap ? [RouteMap()] : []),
      CityMap(romeMap),
    ],
  },
})
export default config
