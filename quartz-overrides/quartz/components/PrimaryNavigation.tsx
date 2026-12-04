import { FullSlug, FilePath, resolveRelative, slugifyFilePath } from "../util/path"
import { QuartzComponent, QuartzComponentConstructor, QuartzComponentProps } from "./types"
import style from "./styles/primaryNavigation.scss"
import { siteIdentity } from "../util/siteIdentity"
// @ts-expect-error Quartz's .inline loader imports this client script as a string at build time.
import script from "./scripts/primaryNavigation.inline"

const navigationItems = siteIdentity.navigation

export default (({ mobile = false } = {}) => {
  const PrimaryNavigation: QuartzComponent = ({ fileData }: QuartzComponentProps) => {
    const current = fileData.slug ?? ("index" as FullSlug)
    return (
      <nav class={`primary-navigation primary-navigation--${mobile ? "mobile" : "desktop"}`} dir="rtl" aria-label={"\u05e0\u05d9\u05d5\u05d5\u05d8 \u05e8\u05d0\u05e9\u05d9"}>
        {mobile && <button
          class="primary-navigation-toggle"
          type="button"
          aria-expanded="false"
          aria-controls="primary-navigation-items"
        >
          <span>{"\u05ea\u05e4\u05e8\u05d9\u05d8"}</span>
          <svg aria-hidden="true" viewBox="0 0 24 24" width="24" height="24">
            <path d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>}
        <ul id={mobile ? "primary-navigation-items" : undefined}>
          {navigationItems.map(({ label, slug }) => {
            const standalone = slug.endsWith(".html")
            const target = standalone ? slug as FullSlug : slugifyFilePath(slug as FilePath, true)
            return (
              <li>
                <a
                  href={resolveRelative(current, target)}
                  class={standalone ? undefined : "internal"}
                  data-router-ignore={standalone ? "true" : undefined}
                  aria-current={fileData.slug === target ? "page" : undefined}
                >
                  {label}
                </a>
              </li>
            )
          })}
        </ul>
      </nav>
    )
  }

  PrimaryNavigation.css = style
  if (mobile) PrimaryNavigation.afterDOMLoaded = script
  return PrimaryNavigation
}) satisfies QuartzComponentConstructor<{ mobile?: boolean }>
