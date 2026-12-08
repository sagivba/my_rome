import rawSiteConfig from "../../site.config.json"
import { FilePath, FullSlug, resolveRelative, slugifyFilePath } from "./path"

type SiteLink = { label: string; slug: string }
type HomeSection = "intro" | "quickLinks" | "statistics" | "content"

type SiteIdentity = {
  siteTitle: string
  baseUrl: string
  explorerTitle: string
  hiddenTopLevel: string[]
  navigation: SiteLink[]
  branding: {
    logo?: { path: string; showTitle: boolean }
    titleSuffix?: string
  }
  home: {
    sections: HomeSection[]
    intro?: {
      heading: string
      text?: string
      photo?: { path: string; alt: string; caption: string; credit: string; source: string; license: string; licenseUrl: string }
    }
    quickLinks?: { heading: string; items: SiteLink[]; style: "cards" | "list" }
  }
  components: {
    navigation: boolean
    explorer: boolean
    routeMap: boolean
    visitStatus: boolean
    breadcrumbs: boolean
  }
}

// prepare-quartz validates the source JSON and writes defaults into this runtime copy.
export const siteIdentity = rawSiteConfig as SiteIdentity

export function siteHref(current: FullSlug, slug: string) {
  return resolveRelative(current, slugifyFilePath(slug as FilePath, true))
}
