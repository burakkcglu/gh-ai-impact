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

## Comparison repos (checked 2026-12-15; dates = committer date of the commit that added the policy, via GitHub API)
| Project | Policy | Date | Source | Status |
|---|---|---|---|---|
| Linux kernel | Allowed with disclosure; "AI agents MUST NOT add Signed-off-by tags." First version asked for "Assisted-by: AGENT_NAME:MODEL_VERSION [TOOL1] [TOOL2]"; 2026-08-03 commit 816d9992d9 "coding-assistants: simplify attribution" changed it to "Assisted-by: LLM". | 2026-01-06 (78d979db6c, coding-assistants.rst); 2026-01-20 (a66437c279, generated-content.rst) | https://docs.kernel.org/process/coding-assistants.html ; https://docs.kernel.org/process/generated-content.html | verified |
| LLVM | "LLVM is liberal about AI-assisted code contributions"; human in the loop; disclosure, e.g. "Assisted-by:" trailer; AI forbidden for "good first issues". | 2026-01-16 (18695b27d5, llvm/docs/AIToolPolicy.md, #154441) | https://llvm.org/docs/AIToolPolicy.html | verified |
| nixpkgs | Allowed with a responsible human in the loop; "Assisted-by:" trailer with tool and model; prose must not be LLM output (wording read via summary, not verbatim). | 2026-05-11 (e0962eb971, "CONTRIBUTING.md: establish initial automation/AI/LLM policy") | https://github.com/NixOS/nixpkgs/blob/master/CONTRIBUTING.md | date verified; quotes from summary |
| FreeBSD | No contributor AI policy found; committers guide describes a post-commit LLM review service ("Reported by: llm-postcr"). | - | https://docs.freebsd.org/en/articles/contributing/ ; committers-guide | no policy found |

## Comparison results (ghai.control_repos; results/tables/control_monthly.csv)
Share of non-merge commits with any AI mark (standard trailers or Assisted-by / AI-used-for / Generated-by), 2026 H2
(Jul 1 - Dec 15): LLVM 23.9%, Linux 13.1%, nixpkgs 7.2%, FreeBSD 3.9%, QEMU 0.4%, Gentoo 0%, NetBSD 0%, Wine 0%.
Before 2025 H2 every repo is at or near 0.
Check of Assisted-by values since 2024 (keyword match for AI tools/models): Linux 6732/6844, LLVM 5556/5599,
nixpkgs 4966/5032, FreeBSD 138/138, QEMU 30/30. Most of the rest are AI tools under custom names; nixpkgs has
51 "nix-init" (not AI). Overcount from non-AI Assisted-by is below 2%.
One Linux commit with author date in 2077 is dropped (future dates are treated as broken).
