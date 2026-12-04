# OSS contribution tracking

Upstream: https://github.com/mozarkai/optics-framework

Tracking only; never merge this branch or base contribution PRs on it.

## Rules
- Verify upstream contribution and AI policies, instructions, PR template, CI and historical rejected PRs. Disclose AI assistance truthfully; respect assignment and approval rules.
- Select open, unassigned issues regardless of author association, without active competing PRs or claimed work; check timelines, comments, linked PRs and current code. Recheck before submission.
- One active upstream PR per organization. Independently base fixes on current upstream target; no stacked PRs. Minimal cohesive change with regression tests, no unrelated refactoring.
- Reproduce, run relevant tests and check fork CI without adding secrets. Record exact SHAs, commands, results and limitations. Do not claim unrun checks passed or submit if validation cannot be established.
- Review diff for scope, compatibility, style, test quality and security. Leave approval/merge to maintainers. Monitor own PR comments and CI and address substantive feedback; do not spam.
- Record issue selection, exclusions, PR links, reviews, CI, blockers and next steps here; no secrets or private details. Pursue an interview through appropriate hiring channels after accepted work.

## Log
- 2026-12-04: Upstream parent verified; tracking initialized. No new contribution submitted.

## 2026-12-04 — upstream triage
- Upstream is mozarkai/optics-framework (not Mozilla.ai). Main at 486d9dfa453ec73becfa180e189710ad4f4a9d0c; fork main at eff2f5695627931cfc44f344bf5788bad9cc6a85. Do not use stale fork main for fixes.
- Read CONTRIBUTING.md, AGENTS.md architecture overview, PR template, tests.yml and tree. Upstream requires conventional commits, rebase/no merge commits, and public-path regression tests; CI tests Python 3.12 across OSes and local browser journeys. Fork tests.yml reports active.
- Enumerated open issue/PR collection pages 1–7 (611 records, page 8 empty), filtered author association MEMBER/OWNER/COLLABORATOR, searched related PRs and inspected candidate discussions. No existing upstream PR by dumm5141-ui found.
- Excluded #989 (open #998), #363 (open #880), #445 (open #908), #471/#472 (closed #838 superseded by open #858), #297 (open #963), #1469 (depends on unmerged #1060), #1433 (another contributor requested it), #524 (closed #552 because architecture changed), #341 (merged #763), #299 (closed #1006 pending real iOS and gating verification, overlaps device discovery). #1589, #1429, #1431, #1440, #1494, #823 have claimed/related work; #328 has claimant and may already be covered; #332 disputed path-related REST design. #746/#754/#774 reported already implemented. #364 maintainer granted another contributor permission. #320 has overlapping PR; #298 claimed. #1470 has stacked related work #1493/#1591. Further candidates #587, #612, #614, #685, #686, #687, #1422, #1427, #1436, #345, #581, #300 have related PRs to verify before any work.
- Review lessons: #552 maintainer requested concise docs, low complexity, rebase-only and closed obsolete implementation. #838/#858 review emphasized public behavior tests, no duplicate tests, bounded memory, original-color equality; #1006 closed over real-device verification and gating. Do not blindly resurrect.
- Local git ls-remote failed DNS; local Python 3.13.5, no Poetry installed. No full checkout or end-to-end run obtained. No fix or PR submitted. Next: finish checking remaining candidate status and current code; prefer a different org if none passes gates. For a viable candidate, verify exact upstream SHA available in fork and test via fork PR CI before upstream PR, without introducing secrets or modifying upstream workflows.

## 2026-12-04 — continuation, cycles 2–4
- Remaining candidates #587 (related open #1411/#844), #612 (#913), #614 (#951), #685 (#944), #686 (#883), #687 (#884), #1422 (#1449), #1427 (#1438), #1436 (#1465), #345 (#1596), #300 (#985/#1094) have overlapping open PRs. #581 needs confirmation of docs repository; no fix selected.
- #1510: maintainer timeline states that remaining work is stacking checked_in_dry_run decorators and binding defaults; part 1 is already addressed in #1190. Verified #1190 is still open and unmerged, and current main step_params.py (blob 70fb6627c52a3036c47ffa0c5bed8991609ddc44) does not contain that decorator. Do not stack or duplicate; revisit only after #1190 merges and check latest main and competing PRs. Search for checked_in_dry_run surfaced #1190 and #1515 only.
- No new contribution commits or PRs. Secondary rate limits recurred in previous cycles; space API requests and stop upon 403. Preserve independent PR base and actual CI verification gates.

## 2026-12-04 — revised workflow
- User removed the maintainer-authorship eligibility restriction; all issue authors may qualify. Repository-specific approval, no duplicate/claimed work, independent PR base, tests and CI gates remain unchanged.
- The hourly schedule is read-only PR status notification; no repository writes, implementation, CI triggers, reviews or tracking updates from the schedule. Implementation, validation and PR creation are separate interactive work.
- Expanded screening: #1582/#1585, #1503/#1508, #1479/#1480, #1549/#1550, #1551/#1552, #1564/#1563, #1555/#1556, #1521/#1522, #1416/#1417, #1477/#1478, #1553/#1554, #1420/#1421, #1502/#1507, #1484/#1485 are overlapping. #1495's None handling is already in main b2bd902 (related #1009). #1523 touches the unmerged runner refactor #1048; #1573 is a follow-up to #1570. Avoid stacking. Local git clone still fails DNS.

## 2026-12-04 — continuation
- Cycles 8–12: checked first 200 open upstream PRs in bulk. #1564 reporter explicitly reserves work until #1563 review; #1523 relies on runner refactor #1048 (verify current base before work); #1573 explicitly follows unmerged trajectory #1570. Small fixes #1321/#1323/#1123/#1140/#1283/#1223/#1246/#1127/#1358/#1290 have corresponding PRs #1322/#1324/#1124/#1141/#1284/#1224/#1247/#1128/#1359/#1293. Exclude duplicates. Python, pytest, pydantic, yaml, httpx, rich, cv2, numpy, pandas installed; GitHub clone still fails DNS. Fork tests.yml verified active earlier. No source changes.

## 2026-12-04 — cycle 26, remaining issue overlap
- New related PR matches (states not individually verified): #1581→#1584, #1543→#1545, #1343→#1347, #1121→#1122, #1180→#1182, #1145→#1147, #1188→#1193, #1189→#1190, #1129→#1130, #1125→#1126/#1267, #1078→#1079, #1073→#1076, #1069→#1071, #1064→#1091, #1052→#1053/#1194/#1298, #299→#1006, #297→#963. Supabase #38377/#44420/#50319/#50682 verified open; #42095 merged. Historical PRs alone are not exclusion; check current state and feedback before taking up abandoned work. No available candidate implemented. No source patches or contribution PRs.

## 2026-12-04 — cycle 28: original async bridge audit
- Current `optics_framework/common/async_utils.py` copied exactly; git hash-object verified 265bd58d59b3a28fc233b211a8f1d45b732df2a3. Isolated Python 3.13 test uses real asyncio/threading, substituted logging and OpticsError/Code imports (not full framework). Calling run_async from its own persistent loop stalls that loop until timeout (0.05 s probe observed 0.051 s). An immediate coroutine TimeoutError also gets misleading configured-duration message (10 seconds, observed <0.001 s); left unchanged for separate compatibility investigation.
- Local candidate adds a same-background-thread guard before scheduling, closes unscheduled coroutine and raises E0102 immediately. Four isolated regression cases (sync success, distinct running loop, real timeout cancellation, same-loop rejection): upstream 3 pass/1 fail; candidate 4 pass. No full suite or concrete production call path established. Searches for run_async/background loop issues/PRs did not reveal direct competing fix, but not exhaustive. No open matching issue identified. Candidate not submitted; verify caller relevance and repository integration before PR. No source commits. Notification automation not used.

## 2026-12-04 — cycle 29: fork-local CI validation PR
- Exact current upstream commit 99765ba57fea5b2dfc4e2b50335efa1e8984858d accessible in fork; created validation/async-bridge-base and fix/async-bridge-reentrant-wait from it. Atomic source + regression test commit acda0d099ffa84606385e6308d293535567c8f00. GitHub compare verified 1 commit ahead, 0 behind, exactly 2 files, 57 added lines, 0 deletions. No main branch changed.
- Re-ran isolated local tests against hash-verified source: baseline 3/4, candidate 4/4, with logging/error stubs. Actual error class API reviewed; new pytest suite uses real framework imports. Playwright driver wrapper calls run_async at line 199; real reentrant application call path not established. No upstream matching issue identified.
- Opened draft FORK-ONLY PR https://github.com/dumm5141-ui/optics-framework/pull/2 (do not merge). CI tests workflow run 47303711268 queued, Greetings 47303711243 in progress at last check. No schedule/automation used for implementation. Do not open upstream PR until actual caller relevance and framework tests are established; keep fork draft isolated. No upstream PR or interview request.

## 2026-12-04 — cycle 30: real framework regression tests
- Downloaded wheel artifact 15825463852 from fork CI run 47303711268. Extracted built package optics_framework-1.11.7. Python 3.13.5 with installed real Pydantic/Rich/pytest. Verified baseline async_utils Git blob hash 265bd58d59b3a28fc233b211a8f1d45b732df2a3. Direct local pytest with real logging and OpticsError imports: original 3 passed/1 failed (wrong timeout message), CI-built candidate 4 passed. Extra actual Playwright driver wrapper test with nested driver.run, no browser or mocks: baseline 1 failed, candidate 1 passed. Artificial callback, no existing internal callback invoking synchronous wrapper found; not a confirmed end-user journey. Combined 3/5 vs 5/5. Local browser executable missing; full checkout DNS unavailable. CI snapshot: wheel, electron, both bare-linux jobs passed; Linux/Windows pytest and desktop running, macOS queued, sample skipped. No upstream PR until CI and relevance established. No product source changes this cycle. Notification automation unchanged.
