# Changelog

## [0.10.0] - 2026-12-02

### Features
- feat(config): filter tools by name with MCP_TOOLS and MCP_EXCLUDE_TOOLS (59a11e8)

### Chores
- chore(deps): bump cachetools to 8.0.4 (4dc93d3)
- chore(fleet): template v1.6.3 (9c7c132)


## [0.9.3] - 2026-11-30

### Bug Fixes
- fix: disable subscriptions/listen so capabilities match behaviour (754a94b)

### Tests
- test: compare parsed hostname and full repr field in URL assertions (f26e1ce)

### Chores
- chore(deps): weekly patch 2026-11-29 (b9c2d7c)


## [0.9.2] - 2026-11-23

### Chores
- chore(fleet): template v1.6.2 (38b2228)
- chore(deps): weekly patch 2026-11-22 (51c18d7)


## [0.9.1] - 2026-11-23

### Features
- feat(release): list the GHCR image in the MCP registry (cfc4ce8)


## [0.9.0] - 2026-11-16

### Chores
- chore(fleet): template v1.6.1 (bd361a3)
- chore(deps): weekly patch 2026-11-15 (bdfea58)
- chore(fleet): template v1.6.0 (1bb6884)


## [0.8.0] - 2026-11-10

### Features
- feat(http): /health route (c1bfb87)
- feat(config): MCP_TOOLSETS (ff049fa)

### Documentation
- docs: Claude Code plugin install (4cac563)

### Chores
- chore(fleet): template v1.5.0 (f57ee9d)


## [0.7.1] - 2026-11-09

### Bug Fixes
- fix(annotations): gate create/patch writes behind approval (5276726)


## [0.7.0] - 2026-11-09

### Features
- feat: add server icon (registry and identity) (b9cc74d)
- feat: cache hints and server identity (4e014bc)

### Bug Fixes
- fix(annotations): require approval on destructive tools (eff3c18)
- fix(registry): title, websiteUrl and runtimeHint in server.json (06332e1)

### Documentation
- docs: link contributing and security policy (c9c1f04)

### Chores
- chore(fleet): template v1.4.1 (beeefb5)
- chore(fleet): template v1.4.0 (fddf3b6)
- chore(deps): weekly patch 2026-11-08 (309ae96)
- chore(deps): weekly patch 2026-11-06 (09562b8)


## [0.6.0] - 2026-11-06

### Features
- feat!: drop Python 3.10 (66cbf8d)

### Bug Fixes
- fix(deps): refresh uv.lock for security advisories (1fc7d4e)

### Chores
- chore(fleet): template v1.3.0 (11a7185)

### Other
- ci: pin reusable workflows to v1.3.1 (7f6b8c9)
- ci: pin reusable workflows to the 3.14-matrix release (162deea)


## [0.5.5] - 2026-11-04

### Chores
- chore(deps): bump fastmcp to 4.1.2 and opentelemetry to 1.45.1 (479b368)


## [0.5.4] - 2026-11-04

### Bug Fixes
- fix(deps): bump authlib, certifi and dnspython for open security advisories (7495a45)


## [0.5.3] - 2026-10-22

### Bug Fixes
- fix(transport): per-phase timeout, GET retries, clean startup (R2) (2451e99)

### Chores
- chore(fleet): template v1.1.1 (a247247)
- chore: adopt the vish288/.github Copier template (v1.1.0) (7d7d642)


## [0.5.2] - 2026-10-18

### Bug Fixes
- fix(ci): dispatch publish with RELEASE_PAT so reconcile's failure path fires (53321ac)
- fix(ci): dispatch-only publish.yml and wait for PyPI propagation (517b714)
- fix(ci): keep retry.sh stdout clean so captured ids aren't corrupted (d8a9d97)
- fix(ci): create the release draft by id, no list-lookup race (105e176)

### Documentation
- docs: describe signed rebase + fast-forward landing in AGENTS.md (5d38924)

### Other
- ci: pin stubs to vish288/.github v1.0.0 (aa3e092)
- ci: top-level PyPI publish job, explicit permissions, SHA pins (b94173a)
- ci: pin stubs to the updated vish288/.github R1a head (aa29491)
- ci: call vish288/.github reusable workflows via stubs (d702f1a)


## [0.5.1] - 2026-10-14

### Documentation
- docs(read-only): surface both modes, add HTTP bearer gate and Dockerfile (331b995)

### Other
- ci(publish): resilient, recoverable publish pipeline (d4e3f11)


### Notes
- Source distributions up to and including 0.5.0 accidentally bundled `mcp-publisher.tar.gz` (about 7.3 MB), the MCP Registry publisher binary that the publish workflow downloaded into the build tree before `uv build`. Wheels were never affected and `pip`/`uv` install the wheel, so there is no runtime impact and those versions are not yanked. The bundled file is a third-party build from modelcontextprotocol/registry (MIT, transitioning to Apache-2.0 per its LICENSE) and was redistributed without its licence text. From this release the build asserts that the sdist contains only tracked files.

## [0.5.0] - 2026-10-13

### Features
- feat(read-only): lock via MCP_READ_ONLY; hide write tools and prompts (e5cb803)

### Tests
- test: consolidate argocd count constants and drop tautologies (6dfc1b0)
- test: merge three redundant argocd behaviour tests (158238f)


## [0.4.0] - 2026-10-12

### Features
- feat!: send tool results as structuredContent objects and drop the placeholder outputSchema (f05e53d)

### Bug Fixes
- fix: correct orphan delete, transport errors, URL redaction, rollback guard (e93bf65)
- fix: surface Argo CD connection errors and harden the test suite (93bd70b)


## [0.3.1] - 2026-10-11

### Bug Fixes
- fix: drop structuredContent from error results so strict MCP clients accept them (4964db3)


## [0.3.0] - 2026-10-11

### Features
- feat!: report expected tool failures with isError (f87cf2e)

### Chores
- chore: gate releases on CI, sign release commits, pin mcp-publisher, deprecate token flags, cap deps (d6ce14e)


## [0.2.0] - 2026-10-10

### Bug Fixes
- fix: correct resource request shapes, block path injection, fix sync/rollback and log caps (review 2026-10-06) (a6e6b8e)

### Documentation
- docs: STE-100 and AEO/SEO pass; refresh related servers (e543ffb)


## [0.1.0] - 2026-10-06

### Features
- feat: initial mcp-argocd server for the Argo CD REST API (9e8f481)

