import { QuartzComponent } from "./types"
import { siteHref, siteIdentity } from "../util/siteIdentity"
import styles from "./styles/identityHome.scss"

export default function IdentityHome(Content: QuartzComponent): QuartzComponent {
  const { sections, intro, quickLinks } = siteIdentity.home
  const Home: QuartzComponent = (props) => {
    const { slug } = props.fileData
    if (slug !== "index") return <Content {...props} />

    return (
      <div class="identity-home" dir="rtl">
        {sections.map((section) => {
          if (section === "intro" && intro) {
            return (
              <section class="identity-home__intro" aria-labelledby="identity-home-intro">
                <h2 id="identity-home-intro">{intro.heading}</h2>
                {intro.text && <p>{intro.text}</p>}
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
              </section>
            )
          }
          return <Content {...props} />
        })}
      </div>
    )
  }
  return Object.assign(Home, Content, { css: [Content.css, styles].flat().filter(Boolean).join("\n") })
}
