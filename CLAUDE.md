# CLAUDE.md

Guidance for Claude Code, and for anyone else, working in this repository.

## What this repository is

A public Claude Code plugin marketplace: a catalog, the plugins that are
distributed from here directly, and their documentation.

```
.claude-plugin/marketplace.json   the catalog, the only file Claude Code reads
<plugin-name>/                    a plugin distributed from this repository
docs/                             generated documentation (do not edit here)
README.md  CLAUDE.md  LICENSE.md  SUPPORT.md  CONTRIBUTING.md
```

An entry's `source` says where its plugin comes from, and the two kinds coexist:

- **A relative path** (`"./claude-usage-limits-skill"`) for a plugin whose code
  lives in this repository. Free and open plugins go here: the code is the point,
  a reader can audit it, and there is no artifact to build or digest to keep in
  step.
- **An `archive`** for a plugin built from a source that is not public. That is
  how `claude-usage-limits` is served: its repository is private, and its zip
  comes from `s3.claudeusagelimits.com` pinned by sha256.

Nothing about the private repository's internals belongs here: not a path, not a
module name, not an internal endpoint. What may be said here is what a user can
already see: commands they run, files under `~/.culp` they own, and behaviour
they can observe. That constraint is about **that** repository, not about
whether this one may hold code.

## The catalog

`.claude-plugin/marketplace.json` is the whole product. Its shape:

- `name` is `culp`. It is **not** `claude-usage-limits`, and that is not a style
  choice: `culp setup` registers a marketplace of its own named
  `claude-usage-limits`, and Claude Code keeps one marketplace per name, so adding
  a second under the same name silently replaces the first. Two distinct names
  let both channels exist. (See the README on why a user should still pick one.)
- `plugins[].name` is an **immutable slug**. Users have the plugin installed
  under it, and renaming the entry breaks their install with `plugin-not-found`.
  To change the label shown in the UI, set `displayName`. If a rename is truly
  unavoidable, add the old slug to a top-level `renames` map so existing installs
  migrate on their next sync.
- `plugins[].source` is an `archive`: an HTTPS URL to a zip, pinned by `sha256`.

Validate any change before pushing it. This is fast, offline, and catches every
schema mistake:

```bash
claude plugin validate .
```

## Publishing a new plugin version

The catalog does not track anything automatically. A release that does not reach
this file reaches nobody who installed from here.

1. **Ship the release from the source repository.** That publishes the plugin zip
   and records its URL and digest in the release registry. Nothing here is
   involved yet.
2. **Read the two values that changed**, from the source repository's registry
   (`api/cli_release/registry/versions.json`, newest release first):
   `plugin_version`, `plugin_zip_url`, `plugin_zip_sha256`.
3. **Edit the entry** in `.claude-plugin/marketplace.json`: `version`,
   `source.url` and `source.sha256`. All three move together. Changing the URL
   without the digest is an install that fails an integrity check; changing the
   digest without `version` is an update most users never receive, because
   `version` is the signal Claude Code compares.
4. **Re-sync the documentation** if the site's docs changed in that release. From
   a checkout of the source repository:

   ```bash
   python scripts/sync_marketplace_docs.py <path-to-this-repo>
   python scripts/sync_marketplace_docs.py <path-to-this-repo> --check   # proves it
   ```

5. `claude plugin validate .`, commit, push.

Then confirm it end to end, in a throwaway config directory so a broken entry
cannot damage your own installation:

```bash
CLAUDE_CONFIG_DIR=$(mktemp -d) claude plugin marketplace add emerickchasse/claude-code-plugin-marketplace-culp
CLAUDE_CONFIG_DIR=$SAME_DIR      claude plugin install claude-usage-limits@culp
```

An install that reports `Plugin archive integrity check failed` means step 3 was
done by halves.

## Adding a second plugin

Append an entry to `plugins`. Nothing else changes: the marketplace name stays
`culp`, the docs tree gains a section, the README gains a row. Pick the `source`
by where the code lives (see above), and give the new plugin its own version
line, because versions are per plugin and never per marketplace.

The steps above about reading `plugin_zip_url` and `sha256` out of a release
registry apply only to `archive` entries. A relative-path plugin has no artifact
and no digest: bump its `version` in the entry, commit, push.

## Documentation is generated

`docs/` is produced by `scripts/sync_marketplace_docs.py` in the source
repository from the same `.mdx` files that render
[claudeusagelimits.com/docs/](https://claudeusagelimits.com/docs/). **Do not edit
anything under `docs/` here.** The next sync overwrites it, and in the meantime
the site and this copy disagree, which is worse than having no copy. Fix the
`.mdx` source instead, then re-sync.

`docs/README.md` is generated too, including its section order.

## Claude Code features this marketplace deliberately does not use

Each of these is documented so nobody spends an afternoon rediscovering why:

- **Plugin hints** (`<claude-code-hint />` from a CLI): only honoured for plugins
  in Anthropic's own `claude-plugins-official` marketplace. A hint naming
  `claude-usage-limits@culp` is silently dropped. `culp` must not emit one.
- **Dependency version constraints via git tags**: Claude Code resolves
  `{plugin}--v{version}` tags on the repository hosting the plugin. `archive`
  sources are not git-backed, so no tag is ever read. The `version` in the entry
  is the authority, and it is why step 3 above insists on it.
- **`relevance` suggestions**: declared on the entry, but they only surface for
  marketplaces an administrator allowlists in managed settings
  (`pluginSuggestionMarketplaces`). For a public marketplace they are inert until
  an organization opts in, which is exactly who they are there for.

## Issues

Issues are the public support channel for bugs and feature requests. Anything
involving an account, a payment or a security report goes to the addresses in
[SUPPORT.md](SUPPORT.md), never into an issue.
