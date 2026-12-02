import { QuartzComponent, QuartzComponentProps } from "./types"
import { classNames } from "../util/lang"
import { joinSegments, pathToRoot, slugifyFilePath, FilePath } from "../util/path"
import { siteIdentity } from "../util/siteIdentity"
import styles from "./styles/siteBrand.scss"

const SiteBrand: QuartzComponent = ({ fileData, displayClass }: QuartzComponentProps) => {
  const logo = siteIdentity.branding.logo
  if (!logo || !fileData.slug) return null
  const home = pathToRoot(fileData.slug)
  const asset = slugifyFilePath(logo.path as FilePath)
  return (
    <div class={classNames(displayClass, "page-title", "site-brand")}>
      <a href={home} class="site-brand__home" aria-label={siteIdentity.siteTitle}>
        <img src={joinSegments(home, asset)} alt="" width="44" height="44" />
        {logo.showTitle && <span>{siteIdentity.siteTitle}</span>}
      </a>
    </div>
  )
}

SiteBrand.css = styles
export default SiteBrand
