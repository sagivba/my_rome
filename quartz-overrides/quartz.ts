import { Explorer } from "@quartz-community/explorer/components"
import { loadQuartzConfig, loadQuartzLayout } from "./quartz/plugins/loader/config-loader"
import { FilePath, slugifyFilePath } from "./quartz/util/path"
import PrimaryNavigation from "./quartz/components/PrimaryNavigation"
import RouteMap from "./quartz/components/RouteMap"
import VisitStatus from "./quartz/components/VisitStatus"
import { SuppressDuplicateTitle } from "./quartz/plugins/transformers/suppressDuplicateTitle"
import IdentityHome from "./quartz/components/IdentityHome"
import SiteBrand from "./quartz/components/SiteBrand"
import PageUpdated from "./quartz/components/PageUpdated"
import { siteIdentity } from "./quartz/util/siteIdentity"

const config = await loadQuartzConfig({
  pageTitle: siteIdentity.siteTitle,
  pageTitleSuffix: siteIdentity.branding.titleSuffix ?? "",
  baseUrl: process.env.QUARTZ_BASE_URL ?? siteIdentity.baseUrl,
})
config.plugins.transformers.splice(1, 0, SuppressDuplicateTitle())

const baseLayout = await loadQuartzLayout()
const beforeBody = baseLayout.defaults.beforeBody ?? []
const { components, home, branding } = siteIdentity
const titleEnd = components.breadcrumbs ? 2 : 1

if (home.sections.some((section) => section !== "content")) {
  const contentPage = config.plugins.pageTypes?.find(({ name }) => name === "ContentPage")
  if (!contentPage) throw new Error("Site identity requires the Quartz content page plugin")
  const contentBody = contentPage.body
  contentPage.body = () => IdentityHome(contentBody(undefined))
  config.plugins.transformers.splice(1, 0, {
    name: "IdentityHomeTitle",
    markdownPlugins: () => [() => (_tree, file) => {
      if (file.data.slug === "index" && file.data.frontmatter) {
        file.data.frontmatter.title = siteIdentity.siteTitle
      }
    }],
  })
}

// Quartz serializes this callback for use in the browser, where imports are unavailable.
const hiddenSlugs = ["tags", ...siteIdentity.hiddenTopLevel.map((path) =>
  slugifyFilePath(path as FilePath, true)
)]
const explorer = Explorer({
  title: siteIdentity.explorerTitle,
  filterFn: new Function("node", `return !${JSON.stringify(hiddenSlugs)}.includes(node.slugSegment)`) as (
    node: { slugSegment?: string },
  ) => boolean,
})

export const layout = await loadQuartzLayout({
  defaults: {
    afterBody: [...(baseLayout.defaults.afterBody ?? []), PageUpdated()],
    header: components.navigation && siteIdentity.navigation.length ? [PrimaryNavigation()] : [],
    left: [
      ...(baseLayout.defaults.left ?? []).map((component, index) =>
        index === 0 && branding.logo ? SiteBrand : component
      ),
      ...(components.explorer ? [explorer] : []),
    ],
    beforeBody: [
      ...beforeBody.slice(0, titleEnd),
      ...(components.visitStatus ? [VisitStatus()] : []),
      ...beforeBody.slice(titleEnd),
      ...(components.routeMap ? [RouteMap()] : []),
    ],
  },
})
export default config
