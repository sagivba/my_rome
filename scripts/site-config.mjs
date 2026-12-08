import { execFileSync } from "node:child_process"
import { readFileSync, realpathSync, statSync, writeFileSync } from "node:fs"
import { createRequire } from "node:module"
import { join, resolve } from "node:path"
import { fileURLToPath } from "node:url"

const root = fileURLToPath(new URL("../", import.meta.url))
const readJson = (file) => JSON.parse(readFileSync(file, "utf8").replace(/^\uFEFF/, ""))
const schema = readJson(join(root, "site.config.schema.json"))

function invalid(path, message) {
  throw new Error(`${path}: ${message}`)
}

// This template uses a small set of JSON Schema keywords. Validate that set
// directly so local setup and CI can check the config before installing packages.
function resolveValue(value, rule, path) {
  if (rule.$ref) rule = { ...schema.$defs[rule.$ref.split("/").at(-1)], ...rule }
  if (value === undefined) {
    if (!Object.hasOwn(rule, "default")) return undefined
    value = rule.default
  }

  if (rule.type === "object") {
    if (!value || typeof value !== "object" || Array.isArray(value)) invalid(path, "expected an object")
    for (const name of Object.keys(value)) {
      if (!Object.hasOwn(rule.properties, name)) invalid(`${path}.${name}`, "unknown setting")
    }
    for (const name of rule.required ?? []) {
      if (!Object.hasOwn(value, name)) invalid(`${path}.${name}`, "required setting is missing")
    }
    return Object.fromEntries(Object.entries(rule.properties).flatMap(([name, property]) => {
      const result = resolveValue(Object.hasOwn(value, name) ? value[name] : undefined, property, `${path}.${name}`)
      return result === undefined ? [] : [[name, result]]
    }))
  }
  if (rule.type === "array") {
    if (!Array.isArray(value)) invalid(path, "expected an array")
    if (value.length < (rule.minItems ?? 0) || value.length > (rule.maxItems ?? Infinity)) {
      invalid(path, "unexpected number of items")
    }
    const items = value.map((item, index) => resolveValue(item, rule.items, `${path}[${index}]`))
    if (rule.uniqueItems && new Set(items).size !== items.length) invalid(path, "duplicate items")
    return items
  }
  if (typeof value !== rule.type) invalid(path, `expected ${rule.type}`)
  if (rule.enum && !rule.enum.includes(value)) invalid(path, `expected one of ${rule.enum.join(", ")}`)
  if (typeof value === "string") {
    const length = [...value].length
    if (length < (rule.minLength ?? 0) || length > (rule.maxLength ?? Infinity)) {
      invalid(path, "unexpected text length")
    }
    if (rule.pattern && !new RegExp(rule.pattern, "u").test(value)) invalid(path, "invalid format")
  }
  return value
}

function checkLinks(links, path) {
  const targets = links.map(({ slug }) => slug.toLowerCase().replaceAll(" ", "-"))
  if (new Set(targets).size !== targets.length) invalid(path, "duplicate navigation targets")
}

function regularFile(path, property, directory = root) {
  const file = resolve(directory, path)
  if (!statSync(file, { throwIfNoEntry: false })?.isFile() || realpathSync(file) !== file) {
    invalid(property, `expected a regular file at ${path}`)
  }
  return file
}

function checkAsset(asset, property) {
  if (!asset) return
  const file = regularFile(asset, property)
  if (asset.endsWith(".png") && readFileSync(file).subarray(0, 8).toString("hex") !== "89504e470d0a1a0a") {
    invalid(property, `expected PNG data in ${asset}`)
  }
}

function validateSite() {
  const config = resolveValue(readJson(join(root, "site.config.json")), schema, "site.config.json")
  const { home, branding } = config
  regularFile(home.markdownPath, "site.config.json.home.markdownPath")
  for (const section of ["intro", "quickLinks"]) {
    if (home.sections.includes(section) && !home[section]) {
      invalid(`site.config.json.home.${section}`, `required by home.sections`)
    }
  }
  checkLinks(config.navigation, "site.config.json.navigation")
  if (home.quickLinks) checkLinks(home.quickLinks.items, "site.config.json.home.quickLinks.items")
  checkAsset(home.intro?.photo?.path, "site.config.json.home.intro.photo.path")
  checkAsset(branding.logo?.path, "site.config.json.branding.logo.path")
  checkAsset(branding.favicon, "site.config.json.branding.favicon")
  return config
}

const optionalPlugins = {
  search: "search",
  darkMode: "darkmode",
  graph: "graph",
  backlinks: "backlinks",
  tableOfContents: "table-of-contents",
  breadcrumbs: "breadcrumbs",
  contentMeta: "content-meta",
  tagList: "tag-list",
  footer: "footer",
}

function prepareRuntime(runtime, config) {
  const { parse, stringify } = createRequire(join(runtime, "package.json"))("yaml")
  const quartzConfigPath = join(runtime, "quartz.config.yaml")
  const quartzConfig = parse(readFileSync(quartzConfigPath, "utf8"))
  for (const [key, name] of Object.entries(optionalPlugins)) {
    const plugin = quartzConfig.plugins.find(({ source }) => source === `@quartz-community/${name}`)
    if (!plugin) invalid("quartz.config.yaml", `optional plugin ${name} is missing`)
    plugin.enabled = config.components[key]
  }
  const theme = quartzConfig.configuration.theme
  if (config.theme.fontOrigin) theme.fontOrigin = config.theme.fontOrigin
  Object.assign(theme.typography, config.theme.typography)
  for (const mode of ["lightMode", "darkMode"]) {
    Object.assign(theme.colors[mode], config.theme.colors?.[mode])
  }
  // Read the homepage and branding from staged content, after the publication filter.
  const content = join(runtime, "content")
  const homeSource = regularFile(config.home.markdownPath, "site.config.json.home.markdownPath (publishable content)", content)
  if (config.branding.logo) {
    regularFile(config.branding.logo.path, "site.config.json.branding.logo.path (publishable content)", content)
  }
  const faviconSource = config.branding.favicon
    ? regularFile(config.branding.favicon, "site.config.json.branding.favicon (publishable content)", content)
    : undefined
  const homeText = readFileSync(homeSource, "utf8").replace(/^\uFEFF/, "")
  const yaml = /^---[ \t]*\r?\n([\s\S]*?)^---[ \t]*(?:\r?\n|$)/m.exec(homeText)
  if (yaml?.index === 0) {
    const metadata = parse(yaml[1])
    if (metadata?.draft === true || metadata?.private === true || metadata?.visibility === "private") {
      invalid("site.config.json.home.markdownPath", "expected a public note")
    }
    if (metadata?.permalink) {
      invalid("site.config.json.home.markdownPath", "the homepage note must not define a permalink")
    }
  }
  // Build a metadata-only root when the config selects only structured sections.
  // This also keeps Markdown-only headings and text out of the root TOC/search index.
  const homeMarkdown = config.home.sections.includes("content") ? homeText
    : `---\n${stringify({ title: config.siteTitle })}---\n`
  writeFileSync(join(runtime, "content", "index.md"), homeMarkdown)
  writeFileSync(quartzConfigPath, stringify(quartzConfig))
  writeFileSync(join(runtime, "site.config.json"), JSON.stringify(config, null, 2) + "\n")

  // Quartz's Head and Favicon plugin both use this PNG. Restore upstream bytes
  // when switching back to the default in an existing runtime.
  const icon = "quartz/static/icon.png"
  const iconBytes = faviconSource
    ? readFileSync(faviconSource)
    : execFileSync("git", ["show", `HEAD:${icon}`], { cwd: runtime })
  writeFileSync(join(runtime, icon), iconBytes)
}

try {
  const config = validateSite()
  const runtime = process.argv[2]
  if (runtime) prepareRuntime(resolve(runtime), config)
  console.log("Site configuration valid")
} catch (error) {
  console.error(`Site configuration error: ${error.message}`)
  process.exitCode = 1
}
