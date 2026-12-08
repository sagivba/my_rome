import { QuartzComponent } from "./types"
import { FilePath, joinSegments, pathToRoot, slugifyFilePath } from "../util/path"
import { siteHref, siteIdentity } from "../util/siteIdentity"
import { HomeStatistics, KnowledgeCatalog, knowledgePath } from "./TravelStatistics"
import { natureCategory, NatureSpeciesList } from "./NatureSpeciesList"
import styles from "./styles/identityHome.scss"

export default function IdentityHome(Content: QuartzComponent): QuartzComponent {
  const { sections, intro, quickLinks } = siteIdentity.home
  const Home: QuartzComponent = (props) => {
    const { slug, relativePath } = props.fileData
    if (slug && relativePath?.replaceAll("\\", "/") === `${knowledgePath}.md`) {
      return (
        <>
          <Content {...props} />
          <KnowledgeCatalog current={slug} allFiles={props.allFiles} />
        </>
      )
    }
    const category = slug ? natureCategory(slug) : undefined
    if (slug && category) {
      return (
        <>
          <Content {...props} />
          <NatureSpeciesList current={slug} allFiles={props.allFiles} category={category} />
        </>
      )
    }
    if (slug !== "index" || (sections.length === 1 && sections[0] === "content")) {
      return <Content {...props} />
    }

    return (
      <div class="identity-home" dir="rtl">
        {sections.map((section) => {
          if (section === "intro" && intro) {
            const { photo } = intro
            return (
              <section class={photo ? "identity-home__intro identity-home__intro--photo" : "identity-home__intro"}
                aria-labelledby="identity-home-intro">
                <div class="identity-home__intro-copy">
                  <h2 id="identity-home-intro">{intro.heading}</h2>
                  {intro.text && <p>{intro.text}</p>}
                </div>
                {photo && (
                  <figure class="identity-home__photo">
                    <img src={joinSegments(pathToRoot(slug), slugifyFilePath(photo.path as FilePath))}
                      alt={photo.alt} fetchpriority="high" />
                    <figcaption>
                      <span>{photo.caption}</span>
                      <span><a href={photo.source}><bdi>{photo.credit}</bdi></a>{" · "}
                        <a href={photo.licenseUrl}><bdi>{photo.license}</bdi></a></span>
                    </figcaption>
                  </figure>
                )}
              </section>
            )
          }
          if (section === "quickLinks" && quickLinks) {
            return (
              <section class="identity-home__links" aria-labelledby="identity-home-links">
                <h2 id="identity-home-links">{quickLinks.heading}</h2>
                <ul role="list" class={`identity-home__links--${quickLinks.style}`}>
                  {quickLinks.items.map(({ label, slug: target }) => (
                    <li><a class="internal" href={siteHref(slug, target)}>{label}</a></li>
                  ))}
                </ul>
                <a class="internal" href={siteHref(slug, "00-Index/Rome-Map")}>רומא על המפה</a>
              </section>
            )
          }
          if (section === "statistics") {
            return <HomeStatistics current={slug} allFiles={props.allFiles} />
          }
          return <Content {...props} />
        })}
      </div>
    )
  }
  return Object.assign(Home, Content, { css: [Content.css, styles].flat().filter(Boolean).join("\n") })
}
