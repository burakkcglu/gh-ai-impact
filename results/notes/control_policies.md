# AI contribution policies of control repositories (checked 2026-12-15)

| Project | Policy | Date | Source | Status |
|---|---|---|---|---|
| Gentoo | Ban: "It is expressly forbidden to contribute to Gentoo any content that has been created with the assistance of Natural Language Processing artificial intelligence tools." Upstream use and AI-related packages excluded; to be revisited. | 2024-04-14 (council vote 6y/0n/1a) | https://wiki.gentoo.org/wiki/Project:Council/AI_policy ; https://projects.gentoo.org/council/meeting-logs/20240414-summary.txt | verified |
| NetBSD | LLM-generated code "is presumed to be tainted code, and must not be committed without prior written approval by core." | 2024-05-15 13:01 UTC: htdocs/developers/commit-guidelines.xml rev 1.11 by riastradh, log message "developers/commit-guidelines: Add clarification about LLMs." | https://www.netbsd.org/developers/commit-guidelines.html ; https://cvsweb.netbsd.org/bsdweb.cgi/htdocs/developers/commit-guidelines.xml (CVS log, read in a browser on 2026-12-15; the 1.10->1.11 diff itself was not opened) | verified (log message) |
| QEMU | 2025: will "not accept contributions where use of AI code generators is either known, or suspected." 2026: relaxed; LLM use allowed for questions/review etc., "Large, heavily LLM-assisted contributions ... currently not allowed", disclosure via `AI-used-for:` trailer. | ban: commit 3d40db0e (committed 2025-06-24); relaxed: commit d16faf69 (committed 2026-12-04) | https://www.qemu.org/docs/master/devel/llm-usage.html ; GitLab API file history of docs/devel/code-provenance.rst and llm-usage.rst | verified |
| Wine | No policy found; gitlab.winehq.org wiki blocks automated access (Anubis). | - | https://github.com/wine-mirror/wine README: "Wine development is hosted at https://gitlab.winehq.org" | policy unknown; GitHub repo confirmed as mirror |

## git log results (ghai.control_repos, author date 2021-01 .. 2026-12-15; results/tables/control_monthly.csv, control_ai_commits.csv)
- Standard AI trailers (configs/ai_signatures.yaml): 0 commits in all four repos.
- QEMU: 30 commits with "Assisted-by: Claude Opus 4.6 (1M context)" (authored 2026-05-04/05, committed 2026-09-17, bsd-user series)
  and 19 commits with "AI-used-for:" (committed 2026-09-10 .. 2026-11-25). All were committed before the relaxed
  policy commit d16faf69 landed (2026-12-04). Whether they went through the exception process was not checked.
- NetBSD: 1 commit with "Assisted-by: Claude:claude-opus-4-7" (2026-06, "Import bind 9.20.24"); the trailer comes from
  the imported upstream (BIND) changelog, not from a NetBSD developer.
- Wine: no AI trailer of any kind, 2021-2026.
