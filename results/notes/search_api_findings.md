# GitHub Search API findings (2026-12-12)

Files: results/tables/search_api_probe.csv, search_agent_prs.csv, search_agent_share.csv,
search_vs_gharchive.csv, search_vs_gharchive_summary.csv. Code: ghai.search_probe, ghai.search_prs, ghai.search_validate.

## Stability
- PR queries: incomplete_results never true; two repeats differ by median 0.001% (max 0.81%, devin).
- Commit queries: incomplete_results true in 84-100% of months; repeats differ by median 6-8%, max 65%.
  Use only as lower bounds / order of magnitude.

## Agreement with GH Archive (Jan-Sep 2025, share of opened PRs by agent login)
- copilot: r = 0.992 over 7 months, median API/GHA share ratio 0.94.
- jules: r = 0.960 (6 months), ratio 0.63. devin: ratio 0.91 but r = -0.02 (GHA sample has ~30 PRs/month, noise).
- claude: too few PRs in the GHA sample (2 in total).
- May 2025: GHA sample day is 2025-05-14, before the Copilot coding agent launch (2025-05-19); API counts the whole month.

## Account names
- Copilot agent PRs are still opened by login "Copilot" (app/copilot-swe-agent) in Nov 2026.
- Found and added: cursor[bot] (app/cursor), claude[bot] (app/claude), google-labs-jules[bot].
- Codex cannot be counted: PRs are opened by the user's account; only the `codex/` branch prefix marks them.

## Open questions (unverified)
- Copilot agent PRs fall from 309,806 (Mar 2026) to 18,652 (Nov 2026); Jules falls sharply in Feb 2026.
  GitHub changelog 2026-06-18 ("Copilot-authored pull requests now included in author searches") says
  `author:<user>` searches now include PRs Copilot opened on the user's behalf (UI first, REST/GraphQL on
  July 16). It does not say the PR author field changed. Explained on 2026-12-16, see copilot_drop.md.
- All-PR volume rises from 4.8 M (Jan 2025) to 37.5 M (Nov 2026); see pr_explosion.md for its composition.
- Search reflects today's state: deleted repos/accounts and spam removals are not counted.
- merged counts are right-censored for recent months.

## Commit search: weekly vs daily windows ("Co-Authored-By: Claude"; results/tables/search_commit_windows.csv)
- 2025-06-02..08: week 32,300 (incomplete); 7 daily queries all complete, sum 32,425 (week is 0.4% lower).
- 2026-06-01..07: week 2,824,892 (incomplete); daily sum 3,556,649, 6 of 7 days still incomplete.
  The weekly window is at least 21% low; daily counts are still lower bounds.
- Conclusion: daily windows give complete counts at 2025 volumes, not at 2026 volumes. Commit counts after
  ~2025 are reported only as lower bounds; exact numbers come from `git log` in selected repos.
- The first attempt failed with a dropped connection on a heavy query; the helper now retries.
