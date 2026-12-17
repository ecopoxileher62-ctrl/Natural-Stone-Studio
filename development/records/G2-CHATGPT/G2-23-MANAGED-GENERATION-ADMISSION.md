# G2-23 — Managed diagnostic generation admission

ChatGPT / Chat; 2026-12-17; issue #61, PR #70; base f5b4a34372e5fc12b6758f2e4129613242e7bd7a.

Hypothesis: schema-valid APP requests may contain constraints not enforced by the current fixed G0 command. A dry preflight must distinguish request validity, native compatibility and actual limited diagnostic admission. G2-22 CI #867 passed all nine focused tests (204 tests, 14 skips; governance 30/30).

Implementation: share style A / seed 43 / 1170x570 admission between preflight and execution. Reject nonzero joint, enforced grade, explicit style strength, nondefault boundary reorganization, active stone limits, process policy and disallowed rotation instead of silently ignoring them. Stock metadata remains unverified; only the diagnostic net is consumed. Dry preflight resolves exact CAD bytes, revalidates native mappings, checks actual frozen-G0 compatibility using a temporary DXF. No generator invocation. APP request adapter exposes preflight separately. G0 still requires all modelspace entities, mm and native origin. Multiple disjoint outer regions and incompatible transforms remain unsupported for generation.

Bounded verification: four focused tests (six unsupported-option subcases) and one routine CI. CI pending. No positive G0 runs in new tests, no ABCDE, no frozen changes, no APP-01 writes. Production remains NOT VERIFIED, G3 blocked. Preflight PASS is not generation or fabrication PASS; stock processing, quantity and 3D cutting remain unverified.
