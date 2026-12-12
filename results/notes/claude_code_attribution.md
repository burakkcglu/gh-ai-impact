# Claude Code commit attribution changes (checked 2026-12-12)

Question: why does the "Generated with Claude Code" commit search count fall after Dec 2025 while
"Co-Authored-By: Claude" keeps rising (results/tables/search_api_probe.csv)?

Sources:
- Changelog: github.com/anthropics/claude-code, CHANGELOG.md (fetched 2026-12-12 via GitHub API).
- Release dates: npm registry, package @anthropic-ai/claude-code, field `time`.

Relevant entries:
| Version | npm release (UTC) | Changelog entry |
|---|---|---|
| 2.0.60 | 2025-12-05 | "Added model name to "Co-Authored-By" commit messages" |
| 2.0.62 | 2025-12-09 | "Added `attribution` setting to customize commit and PR bylines (deprecates `includeCoAuthoredBy`)" |
| 2.1.9  | 2026-01-15 | "Added session URL attribution to commits and PRs created from web sessions" |

Status: the timing fits (attribution settings reworked in Dec 2025, drop visible from Jan 2026), but the
changelog does not state that the default commit text stopped including "Generated with Claude Code".
Report this as unverified. The co-author line with a model name ("Co-Authored-By: Claude Opus ...")
still matches our "Co-Authored-By: Claude" pattern.
