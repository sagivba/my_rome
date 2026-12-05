import type { Root } from "hast"
import type { QuartzTransformerPlugin } from "../types"
import { markLegacyWalkingButtons } from "../../components/routeWalkingLinks"

export const LegacyRouteButtons: QuartzTransformerPlugin = () => ({
  name: "LegacyRouteButtons",
  htmlPlugins() {
    return [() => (tree: Root, file) => {
      const meta = file.data.frontmatter
      // Only existing advisory route pages without the shared frontmatter map.
      // Their source links are already subject to the route-specific release gates.
      if (meta?.type !== "route" || !meta.route_access_notice || meta.route_map) return
      markLegacyWalkingButtons(tree)
    }]
  },
})
