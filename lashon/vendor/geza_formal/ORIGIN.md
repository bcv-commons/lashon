# geza's formal rule keys, kinds and findings format (copies)

Copied unchanged on 2026-12-15 from the source-side project geza (its internal-docs/tbta-line/formal/, not in its git),
sent by geza in its message 2026-12-15-0320 and placed under the MIT licence by the owner's confirmation the same day
("Copyright (c) 2026 the bcv-commons contributors", as geza's LICENSE).

| file | sha256 (first 12) | what |
|---|---|---|
| findings.py | 93974e56af44 | the findings record format (schema rk-findings/1) and the rule-set query form |
| rule_keys.py | 7272afd5e874 | computed keys for a rule, its structures and cells; the normaliser rk-norm/1 |
| rule_kinds.py | cdf32183d8df | rule kinds as predicates (rk-kinds/1) |

They hold field, table and operation names of the decoded rule format, and no rule content. `rule_keys.py` names two
input paths of geza's machine (PROJ_JSON, FAMILIES); a caller sets them before `main()`. Kept byte for byte so that keys
made here join with geza's and research's; a change is made in a wrapper, not in these files.
