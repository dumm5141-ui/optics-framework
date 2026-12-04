# Issue 329 / upstream PR 1603 — cycle 287

- Upstream PR: https://github.com/mozarkai/optics-framework/pull/1603
- Original PR head (verified cycle 286): `0810a9bb4d984592ef2403918ae5709714eb0a74`, open/unmerged, reported not mergeable.
- Upstream base: `050f8ea95ed27bb2827d83e493738815d92057c3` (candidate zero behind as of cycle 286).
- Fork-only validation PR: https://github.com/dumm5141-ui/optics-framework/pull/4 (do not merge).
- Candidate: `62901459dd69a5dacfea51030e3bdbfd5ed96726`, validation/329-sync-cycle-275. Preserves original three commits via a merge commit, resolves overlapping docs, adds failure screenshot/page source regression. Eight expected changed files against pinned upstream.
- Native workflow: https://github.com/dumm5141-ui/optics-framework/actions/runs/47394817599

## Evidence

Linux pytest job 145257430047: 1361 pass, 50 skip, 2 expected fail; Windows pytest job 145257430250: 1293 pass, 118 skip, 2 expected fail. Counts derived from pytest progress characters in logs. Both successful; checkout log identifies candidate merge. Regression present in candidate and no skip for it reported; individual result not separately logged. Electron, both desktop jobs, wheel, and both bare Linux jobs successful. Playwright sample job skipped. macOS job 145257430061 cancelled with no steps, cause unknown. Targeted retry accepted cycle 285; replacement job 145267907216 still queued cycle 287; eight successes preserved. No new code failure observed.

## Release gate

Do not update upstream PR until native validation gate satisfied. Recheck upstream main and original head before non-force fast-forward; preserve original commits. No new upstream PR or interview request yet. No workflow, secret or notification automation changes. This record is tracking only.
