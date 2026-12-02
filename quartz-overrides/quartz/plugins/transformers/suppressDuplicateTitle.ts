import { Root, Heading } from "mdast"
import { toString } from "mdast-util-to-string"
import { QuartzTransformerPlugin } from "../types"

const normalize = (value: string) => value.trim().replace(/\s+/g, " ")

export const SuppressDuplicateTitle: QuartzTransformerPlugin = () => ({
  name: "SuppressDuplicateTitle",
  markdownPlugins() {
    return [
      () => (tree: Root, file) => {
        if (file.data.slug === "index") return

        const firstContentIndex = tree.children.findIndex((node) => node.type !== "yaml")
        const first = tree.children[firstContentIndex] as Heading | undefined
        const frontmatter = file.data.frontmatter
        const pageTitle = normalize(
          String((frontmatter?.name_he as string | undefined) ?? frontmatter?.title ?? ""),
        )

        if (first?.type !== "heading" || first.depth !== 1 || !pageTitle) return

        const heading = normalize(toString(first))
        const suffix = heading.slice(pageTitle.length).trimStart()
        const duplicatesTitle =
          heading === pageTitle || (heading.startsWith(pageTitle) && /^(?:\(|-|\u2013|\u2014|:)/.test(suffix))

        if (duplicatesTitle) tree.children.splice(firstContentIndex, 1)
      },
    ]
  },
})
