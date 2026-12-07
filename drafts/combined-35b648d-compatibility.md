# Current-main cross-draft compatibility audit

Tracking-only diagnostic; not a combined production submission or a native test pass.

Base commit: `35b648d4d47529ffacb82f5a78b150e5f02f4797`; base tree: `20b3b261482322ed0f25748d9d057de65957e8d3`.

| Contribution | Verified input tree | Changed paths |
|---|---|---:|
| Assertion recording v4 | `5a1ef45d34db81855ec72af6a5915b70785570fd` | 9 |
| Window geometry v2 | `f30f04f1b94e1ad1a0eeec4a1c2742dda0c2dd37` | 11 |
| Selenium HTTP v8 | `e4377dbbe541d63c37be222eede089f3a855b930` | 4 |
| Builder discovery v2 | `5fbd0139b1a092069eb51ce1300c7515ac2ead09` | 2 |

Combined unattached tree: `d50938de5fab66ce71bb76fd616a96b7f4a35340`. Exactly 24 changed paths, zero deletions, 22 distinct unchanged contribution blobs. Both overlapping files independently retrieved and compared with reconstructed contents.

- `CLAUDE.md` (`9ba045c6ffdebc17f9ae978edbee5c4d1c970e25`): line 302 shared edit reconciled by retaining config-handler anchor 428 and window-geometry anchor 139. Other documentation changes preserved, including literal `$${name}` escape syntax.
- `optics_framework/common/screen_snapshot.py` (`9f8bfa6bd980709c98fcecf46e4c44c65b2a462b`): assertion-recording changes retained and exactly three geometry substitutions applied (import and two call sites). Reverse geometry substitutions reproduce original upstream snapshot file byte-for-byte.
- Targeted documentation-anchor audit: 81/81 recognized anchor pairs referencing eleven changed Python files match their declared symbols within the upstream three-line tolerance. Used equivalent matching logic from actual `tests/units/test_claude_md_anchors.py`; did not execute full native test.

Separate candidates and workflows remain unchanged. No full native pytest, pre-commit, layer or combined behavioral execution; no production branch change, upstream submission, or merge. Unattached Git tree is an evidence reference, not a durable branch or commit; reconstruct from the input trees if it becomes unavailable.
