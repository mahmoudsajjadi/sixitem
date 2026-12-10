<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- DRAFT ONLY. Not submitted. No CONTRIBUTING.md was found at SWE-bench/SWE-bench (HTTP 404,
     2026-11-24). The SWE-bench/experiments README describes submissions (entries under
     evaluation/<split>/<date+model>/ with metadata.yaml, README.md and results/) and uses
     issues for verification requests. Check which repository hosts leaderboard display code
     before opening, and search existing issues first. -->

# Suggestion: show net items to the next rank on the leaderboard

**Problem.** Adjacent leaderboard entries are often a few items apart. On SWE-bench Verified
(500 instances), a gap of fewer than six resolved instances cannot be significant under an
exact McNemar test for any overlap between the two submissions. In our audit of 35 Verified
submissions (experiments commit 40f164d), 15 of 31 adjacent pairs with unequal scores were
below that floor; on Lite, 24 of 28.

**Proposal (optional, display only).** Add a column "net instances vs. next rank" (k), or a
small marker when k < 6. Because per-instance `resolved` lists are already public in
`SWE-bench/experiments`, the exact paired p-value between adjacent entries could also be shown.

**Disclosure.** I am an author of the paper reporting this audit (https://github.com/mahmoudsajjadi/sixitem) and of the MIT
package `sixitem`, which computes these numbers from `results.json`. Happy to help implement it.
