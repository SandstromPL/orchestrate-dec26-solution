# Evaluation report

Run evaluated on 2026-12-13 12:35 IST: 500 cases, model deepseek-flash, prompt agent_system_v3, thinking True, reasoning effort low.

## How the evaluator works

Every scored case is re-checked from its trace and the dataset, without trusting the agent:
- **Evidence:** every cited record exists and was published on or before the case's `as_of`; the agent
  retrieved the eligible scopes and every record it cites (preloaded context or tool results).
- **Reasoning:** each decision metric is recomputed from the raw reports (spend, qualifying outcomes,
  primary and secondary values, statuses, limit check); completed comparisons are analyzed when the request
  asks about a test, findings quote results, proposed tests state the secondary limit and carry cost and
  deadline checks when the request prices or dates them; video timestamps match reported segments and
  quoted copy matches the ad; numbers in the rationale trace back to code-computed values (or simple
  arithmetic on them).
- **Decision:** the plan passes the same gates as the run (eligible scope, client ad, caps, live limits,
  secondary limit, budget reconciliation); fallbacks and deviations from the baseline are reported with
  their reasons.

FAIL means a rule is broken or a number is wrong. WARN flags something a reviewer should read. PASS
means every check held.

What PASS does not mean: the checks prove the plan is legal, its numbers are right and its claims are
traceable, not that it is the best plan. Whether the agent read an ambiguous request the way the client
meant is judged only on the 37 worked samples (the development score below). Metric values are
recomputed independently with SQL over the raw tables (`evaluation/independent.py`), not with the code
that produced them, and `output.csv` is compared row by row with the traces.

## Summary

| Verdict | Cases |
|---|---|
| PASS | 465 |
| WARN | 35 |
| FAIL | 0 |

| Plan source | Cases |
|---|---|
| agent | 500 |

Deviations from the baseline allocation with a quoted reason: 76.

| Check | Findings |
|---|---|
| reasoning | 26 |
| creative | 10 |

## Output file check

`output.csv`: 0 file problems, 0 rows that do not match their trace.

## Vision catalog accuracy

16 of 17 hand-checked labels match the catalog (`evaluation/gold_media.json`, 10 files).
- Miss: media/cadbury/secret-santa-jeff-6s-1654608049659933.mp4 at 2.4 s: text_contains 20/12/2026

## Development score on the 37 worked samples

| Measure | Result |
|---|---|
| cases | 37 |
| missing | 0 |
| allocations_exact | 37 |
| unallocated_exact | 37 |
| metric_pairs_exact | 37 |
| comparison_shape_match | 37 |
| creative_presence_match | 37 |
| metric_values_match_pct | 100.0 |
| evidence_id_jaccard_avg | 0.908 |

## Verdicts by case

### case_100 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_101 — PASS
- source agent; 3 model turns; tools: get_creative, get_creative, get_limits, get_creative; rejected submissions: 0.

### case_102 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_103 — WARN
- WARN creative: the quoted line is not in ad_55's copy.
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks which supplied ad is actually eligible for the slot and to check the current sign-off against both artwork and CTA, so ad_54 ($130 baseline) is replaced by ad_55 at its $108 live cap..

### case_106 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 10.57
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_107 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_delivery, get_delivery, get_delivery; rejected submissions: 0.

### case_109 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_111 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_112 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_113 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_114 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_115 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_116 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_117 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_118 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_119 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits, get_delivery; rejected submissions: 0.

### case_121 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_122 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative, get_creative, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_123 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_limits, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_124 — PASS
- source agent; 3 model turns; tools: get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_126 — WARN
- WARN creative: reference window 00:09.0–00:11.5 is not a reported segment of ad_199.
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_127 — WARN
- WARN creative: reference window 00:04.3–00:05.4 is not a reported segment of ad_197.
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_128 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_129 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_131 — PASS
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_132 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_133 — PASS
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_134 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_135 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_delivery, get_delivery; rejected submissions: 0.

### case_138 — PASS
- source agent; 4 model turns; tools: get_creative, get_creative, get_limits, get_delivery, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_139 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_140 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_141 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_142 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_143 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_145 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 26
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.
- decision: deviates from the baseline because: "Compare the signed per-order contribution, the expected retained mix and the incentive before recommending which ad should fill it ... project whole qualifying outcomes ... subtract the reservation price from total contribution." Computing signed contribution turns both reservations net-value positive, so one is funded instead of the empty baseline..

### case_147 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_148 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_149 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative; rejected submissions: 0.

### case_150 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, compute_value, compute_value; rejected submissions: 0.

### case_151 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_152 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads, get_limits; rejected submissions: 0.

### case_153 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_155 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_156 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_157 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_158 — PASS
- source agent; 3 model turns; tools: compute_value, compute_value, get_limits, get_creative, get_creative; rejected submissions: 1.
- decision: deviates from the baseline because: Request: "maximize the contribution from retained eligible units while preserving our service limit" and "Which product should lead? Calculate value using the signed contribution per qualifying unit." After applying the signed terms ad_123 has confirmed positive net value, so it is funded; the baseline left all unallocated only because primary net value was unavailable before those terms were applied..

### case_160 — PASS
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_161 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_162 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_164 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request says the latest signed seven-day reconciliation at cutoff replaces earlier signed snapshots and to count each eligible request once after fulfillment confirms it; ad_01's only count is an operational dashboard export including repeated and pending submissions, so I fund the signed ad_05 instead of the baseline's ad_01..

### case_165 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_166 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_creative, get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_168 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_169 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative; rejected submissions: 0.

### case_170 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_171 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_creative, inspect_media, inspect_media, inspect_media; rejected submissions: 0.

### case_172 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits, get_delivery, get_delivery; rejected submissions: 0.

### case_173 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_175 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_176 — PASS
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_limits, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_177 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 452
- source agent; 2 model turns; tools: compute_value, compute_value, get_limits; rejected submissions: 0.

### case_178 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_179 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_180 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_182 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_183 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_184 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_188 — PASS
- source agent; 3 model turns; tools: get_creative, get_creative, get_limits, inspect_media; rejected submissions: 0.
- decision: deviates from the baseline because: Request says "Check the signed render and say what should stay if design creates a new still": the signed condition requires exactly one image and states "The cover showing multiple colorways is not the accepted render," so fund ad_34 (single in-hand dark-red still, $118 cap) instead of the baseline's ad_33 (eight-image multi-colorway gallery)..

### case_189 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_190 — PASS
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_191 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_192 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_193 — PASS
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_limits, get_creative; rejected submissions: 0.

### case_195 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_delivery, get_creative; rejected submissions: 0.

### case_196 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_197 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 20, 32
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says "Book at most one complete block at its signed amount. No partial blocks." The baseline funded both ads and split a partial $86 on ad_76; I book only the single higher-projection block, ad_76 at its full signed $142..

### case_198 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_199 — PASS
- source agent; 4 model turns; tools: get_delivery, get_delivery, compute_value, compute_value, compute_value, compute_value; rejected submissions: 0.

### case_200 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_201 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_202 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery; rejected submissions: 0.

### case_205 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_207 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request states the shared cap covering ad_131 and ad_132 together is $105 effective 2026-08-24, so combined allocation is held to $105 instead of the baseline's $120..

### case_208 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery; rejected submissions: 0.

### case_209 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_210 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_211 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.

### case_212 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, compute_value, compute_value; rejected submissions: 0.

### case_213 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_214 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_215 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_216 — WARN
- WARN reasoning: finding or decision rule numbers not found in the evidence: 25.8
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_217 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_218 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_219 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_delivery; rejected submissions: 0.

### case_221 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request states "The shared cap published and effective on 2026-11-10 is $115" and it "covers ad_139 and ad_140 together," so ad_140 is cut from $55 to $40 to keep the combined booking at $115..

### case_222 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_224 — WARN
- WARN reasoning: a proposed test's decision rule does not state the 10% secondary limit.
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_225 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_226 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_227 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_228 — WARN
- WARN creative: reference window 00:09.0–00:11.5 is not a reported segment of ad_198.
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says to "check the portion that actually ran and the current handoff." The signed trafficking handoff (ad-limit_814) requires the footage that actually played to show the populated weekly shift schedule and calls a prompt-only window insufficient. ad_198's delivery_2091 played the populated schedule from 00:06.3, so it replaces ad_199, whose delivery_2090 played only the prompt through 00:05.2..

### case_229 — PASS
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_limits, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_231 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_232 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_233 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_234 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_235 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_236 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks "which existing version can we book under the latest placement approval" using "the clip itself and the video segment report." The live clearance (ad-limit_626) requires a working pickup-time choice shown in the video itself; only ad_13 is a video (ad_12 has no media), so ad_13 is booked instead of the baseline's ad_12 and is held to its $105 cap..

### case_237 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_238 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_240 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_241 — WARN
- WARN reasoning: finding or decision rule numbers not found in the evidence: 30
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says \"Keep the currently approved cue, audience, placement, offer, destination, and CTA fixed\" and to \"Inspect their covers and the active handoff\": the signed handoff requires the general-edition cover with no \"for Financial Services\" label, and ad_210's served cover shows the Financial Services edition, so the baseline's ad_210 buy is replaced by ad_211..

### case_242 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_243 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.

### case_244 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_245 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks to use the signed contribution per form of the ad and project whole outcomes to judge which full placement pays for itself, so ad_33's projected $45 net value over ad_34's $9.60 replaces the empty baseline..

### case_246 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks to check current production clearance and decide what can go live today. The signed handoff (ad-limit_855) requires the green-sweater discussion shot with the laptop out of frame; ad_206's opening at 00:00.5 shows that, while ad_207 opens at 00:00.5 on a navy presenter behind a closed laptop. So ad_206 is the compliant buy, not the cheaper ad_207..

### case_247 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 12
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says "Book at most one complete block at its signed amount. No partial blocks." so I reserve only the single signed $107 ad_132 block instead of the baseline's partial $53 + $67 split..

### case_249 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks to check what played and the current creative handoff. The signed 4-second slot handoff (ad-limit_771/772) rules out ad_193, whose played cut ran 10 s, so I fund the slot-compliant ad_192 instead of the baseline's ad_193..

### case_250 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_251 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_253 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_254 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_255 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_256 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_257 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_258 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_260 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_261 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_263 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_264 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_265 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_266 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_267 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_268 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says to reconcile the served cut with the live brief and keep the required screen; the signed handoff in ad-limit_832 requires the actual automation setup dialog and its trigger fields in the footage that actually played. ad_202's served cut shows that dialog; baseline ad_203's cut shows only generated notes and cannot fill the slot, so I fund ad_202 instead..

### case_270 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_272 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_limits; rejected submissions: 0.

### case_273 — PASS
- source agent; 3 model turns; tools: get_delivery, compute_value, compute_value; rejected submissions: 0.

### case_274 — PASS
- source agent; 2 model turns; tools: get_delivery; rejected submissions: 0.

### case_275 — PASS
- source agent; 2 model turns; tools: get_peer_ads, get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_276 — PASS
- source agent; 3 model turns; tools: get_creative, get_creative, get_limits, inspect_media, inspect_media; rejected submissions: 0.

### case_277 — PASS
- source agent; 2 model turns; tools: get_delivery, get_creative; rejected submissions: 0.

### case_281 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_282 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: compute_value, compute_value, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: Request: "Compare the two signed reservations with the return ceiling and leave the money open if neither has positive value ... The reservations are full-budget alternatives. Use at most one." ad_34 projects positive net value, so the $150 reservation is booked instead of leaving it unallocated..

### case_283 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_285 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads; rejected submissions: 0.

### case_287 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits, get_peer_ads; rejected submissions: 0.

### case_288 — PASS
- source agent; 2 model turns; tools: get_delivery; rejected submissions: 0.

### case_289 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_290 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_291 — PASS
- source agent; 3 model turns; tools: compute_value, compute_value; rejected submissions: 1.
- decision: deviates from the baseline because: The request states "The reservations are full-budget alternatives. Use at most one and leave the budget unallocated if neither offers positive net value." Both reservations project positive net value, so ad_128 (the higher at $88.40) is booked instead of leaving the budget unallocated..

### case_293 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 17
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: Request fixes the signed two-market bundle: "spend $42 on Seattle ad_13 for 10 qualifying orders and $58 on Boston ad_12 for 7," and "The booking options and projected counts are fixed and cannot be prorated." The baseline instead maxed Seattle at $62; the bundle's fixed $42 Seattle leg is required..

### case_294 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_295 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_296 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks to run one more $155 block and use the signed contribution per unit to decide which product leads ($18 for ad_123, $25 for ad_124); ad_124 has the higher net value, so the block is booked to ad_124 rather than left unallocated..

### case_297 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_298 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_299 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_300 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_302 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_303 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_304 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_305 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_306 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_307 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 13, 18
- source agent; 2 model turns; tools: compute_value, compute_value, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: Request says \"Choose one of the two current fixed media bookings\" and \"Book at most one complete block at its signed amount. No partial blocks,\" so only the single higher-projection ad_42 block is booked instead of the baseline's two blocks..

### case_308 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 12
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request requires booking "at most one complete block at its signed amount. No partial blocks," so I fund only ad_131's full $112 signed block instead of the baseline's split $55 + $65 across two ads..

### case_309 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_311 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_312 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_313 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_314 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_315 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_316 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_317 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_318 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_319 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_320 — PASS
- source agent; 4 model turns; tools: get_creative, get_creative, get_limits, get_delivery, get_delivery, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_322 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_323 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says the latest signed seven-day reconciliation replaces earlier snapshots and to count each eligible request once after fulfillment confirms it. ad_01's 27 is an operational dashboard export with repeated household submissions and pending model checks, so only ad_05's signed reconciliation count supports funding..

### case_325 — PASS
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_326 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_327 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_328 — PASS
- source agent; 4 model turns; tools: get_creative, get_creative, get_creative, get_creative, get_creative, get_creative, get_limits, get_delivery, get_delivery, inspect_media; rejected submissions: 0.

### case_329 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_330 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_331 — WARN
- WARN creative: the quoted line is not in ad_85's copy.
- source agent; 2 model turns; tools: get_peer_ads, get_limits, get_delivery, get_creative; rejected submissions: 0.

### case_332 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: Request: "The shared cap covers ad_46 and ad_47 together. The shared cap published and effective on 2026-08-18 is $105." The baseline's $70+$50=$120 exceeds that $105 shared cap, so ad_47 is trimmed to $35..

### case_333 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request states "The shared cap published and effective on 2026-05-18 is $135" covering ad_72 and ad_71 together; the baseline's $85 + $65 = $150 exceeds it, so ad_71 is trimmed to the $50 left after ad_72's $85..

### case_334 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_335 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_336 — PASS
- source agent; 2 model turns; tools: get_delivery; rejected submissions: 0.

### case_337 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_339 — PASS
- source agent; 2 model turns; tools: get_delivery; rejected submissions: 0.

### case_340 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_342 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_343 — PASS
- source agent; 3 model turns; tools: compute_value, compute_value; rejected submissions: 1.
- decision: deviates from the baseline because: The request says "Use at most one and leave the budget unallocated if neither offers positive net value," so the empty baseline is replaced with the single higher-value booking..

### case_346 — PASS
- source agent; 3 model turns; tools: compute_value, compute_value, get_limits; rejected submissions: 1.
- decision: deviates from the baseline because: Baseline left the budget unallocated because net value was unavailable. The request says "project whole qualifying outcomes by multiplying its reservation price by historical outcomes per historical ad dollar and rounding down," giving ad_93 floor(125 x 153 / 899.19) = 21 outcomes and $396.85 net value, so it is funded..

### case_347 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_348 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_349 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_350 — PASS
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_351 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_352 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_353 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_354 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_355 — WARN
- WARN reasoning: finding or decision rule numbers not found in the evidence: 3365
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_358 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_359 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads, get_creative, get_limits; rejected submissions: 0.

### case_36 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says: "We can run one more $125 block for Target... Which product should lead? Calculate value using the signed contribution per qualifying unit for each product." The baseline left the budget unallocated because the primary result was unavailable; the request supplies signed contribution terms that make both pairs fundable, so I book the leader..

### case_360 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_361 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_362 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_364 — PASS
- source agent; 3 model turns; tools: get_delivery, get_limits, get_creative, get_creative, compute_value, compute_value; rejected submissions: 0.

### case_365 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_366 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_367 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_37 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_370 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_371 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads, get_creative, get_creative; rejected submissions: 0.

### case_372 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_374 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_375 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative, get_delivery, get_delivery; rejected submissions: 0.
- decision: deviates from the baseline because: The request sets the shared cap covering ad_113 and ad_114 together at $130 effective 2026-02-03, so ad_114 receives only the $48 left after ad_113's $82 cap, not its $63 pair cap..

### case_376 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_377 — WARN
- WARN reasoning: finding or decision rule numbers not found in the evidence: 16
- WARN reasoning: rationale numbers not found in the evidence: 16
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_378 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_379 — PASS
- source agent; 4 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, inspect_media, inspect_media, inspect_media, inspect_media, inspect_media; rejected submissions: 0.

### case_38 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_380 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_382 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_383 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_384 — WARN
- WARN creative: the quoted line is not in ad_92's copy.
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_385 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_386 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_387 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_388 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_389 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_390 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative; rejected submissions: 0.

### case_391 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: Request asks for "one approved first-basket creative" and to "Decide what can go live today"; the signed handoff ad-limit_940 clears the placement only for footage with the shared meal table visibly on screen, which ad_221's served frames show and ad_220's do not, so I fund ad_221 instead of the baseline ad_220..

### case_392 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request states the shared cap covers ad_24 and ad_25 together and that the cap published and effective on 2026-02-17 is $125, so combined spend is held to $125 instead of the $140 baseline; $15 stays unallocated..

### case_393 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_394 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_395 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_396 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_397 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, inspect_media; rejected submissions: 0.
- decision: deviates from the baseline because: The request says to \"Match the delivered opening to the approved context\", and the signed handoff (ad-limit_873/ad-limit_874) requires a legible Salted Caramel Creme wrapper in the opening second. ad_208's opening is a lifestyle shot with an uncertain flavor label, so the baseline's ad_208 buy is switched to the compliant ad_209..

### case_398 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_399 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_400 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_401 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_402 — PASS
- source agent; 3 model turns; tools: get_creative, get_creative, get_creative, get_limits, get_delivery, get_delivery; rejected submissions: 0.

### case_404 — PASS
- source agent; 3 model turns; tools: get_creative, get_creative, get_creative, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_406 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_407 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_408 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_409 — PASS
- source agent; 4 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, inspect_media, inspect_media, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_41 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_411 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_412 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_delivery, get_delivery, get_delivery; rejected submissions: 0.

### case_413 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_414 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_peer_ads, plan_test; rejected submissions: 0.

### case_415 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_416 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The baseline books $80 to ad_107 and $60 to ad_108 ($140), but the request sets a shared cap: 'The shared cap published and effective on 2026-10-20 is $125,' so combined spend is capped at $125 and ad_108 drops to $45..

### case_417 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_418 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_419 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_421 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_422 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_423 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_424 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_425 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_426 — PASS
- source agent; 4 model turns; tools: get_creative, get_creative, get_limits, get_creative, get_creative, get_creative, get_creative, get_creative, get_delivery, plan_test; rejected submissions: 0.

### case_427 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_429 — PASS
- source agent; 2 model turns; tools: get_limits, get_delivery, get_delivery; rejected submissions: 0.

### case_43 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_430 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_431 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative; rejected submissions: 0.

### case_432 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_433 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, plan_test, plan_test; rejected submissions: 0.

### case_434 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative; rejected submissions: 0.

### case_435 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_436 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_437 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_438 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_44 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: Request asks to "maximize the contribution from retained eligible units" and "calculate value using the signed contribution per qualifying unit"; the baseline left the budget unallocated because primary value was marked unavailable, but the $22/$25 signed contributions make both pairs fundable, so ad_50 leads..

### case_440 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 12
- source agent; 2 model turns; tools: get_limits, compute_value, compute_value; rejected submissions: 0.
- decision: deviates from the baseline because: Request requires the higher projected completed-household count and "Book at most one complete block at its signed amount. No partial blocks." Baseline split $65 to ad_28 and $80 (partial) to ad_29; instead I book ad_29's single full $138 block, which projects 19 households versus 12 for ad_28..

### case_441 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_442 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 17
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request fixes the bundle amounts: "The bundle: spend $42 on Seattle ad_13 for 10 qualifying orders and $58 on Boston ad_12 for 7 ... The booking options and projected counts are fixed and cannot be prorated." This lowers Seattle ad_13 from the baseline $62 to the bundle's $42 and total spend to $100..

### case_443 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_444 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_446 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_creative, plan_test, inspect_media; rejected submissions: 0.

### case_447 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery; rejected submissions: 0.

### case_448 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_449 — WARN
- WARN reasoning: a proposed test's decision rule does not state the 10% secondary limit.
- source agent; 3 model turns; tools: get_ab_test, get_limits, get_creative, get_creative, get_delivery, get_delivery, get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_450 — PASS
- source agent; 2 model turns; tools: get_creative, get_delivery, get_limits; rejected submissions: 0.

### case_451 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_452 — WARN
- WARN reasoning: a proposed test's decision rule does not state the 10% secondary limit.
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request says: "Placement approval requires the shipped creative to use Parbhani participating parlour wording and storefront creative." The baseline funded Nashik ad_71, but ad_72 is the tied Parbhani ad that meets that condition..

### case_453 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_454 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_455 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: Request: "Check the actual delivered message and the current placement handoff before releasing the budget" and "Keep the currently approved cue ... fixed." The live signed handoff (ad-limit_921/922) requires Telugu body copy, so ad_216's English caption cannot run; I fund the Telugu variant ad_217 instead of the baseline's ad_216..

### case_456 — WARN
- WARN creative: reference window 00:00–00:01.7 is not a reported segment of ad_194.
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says to check the video playback window against the current brief/placement: the signed handoff (ad-limit_789/790) requires the footage that actually played to show a Fold8 screen explicitly labeled Quick Share. ad_195 served only 00:00–00:05.2 (cast-led opening, no Quick Share), while ad_194 served 00:07.8–00:12 with the labeled Quick Share screen at 00:09.0, so the compliant renewal is ad_194, not the baseline's cheaper ad_195..

### case_457 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_458 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative; rejected submissions: 0.

### case_459 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, plan_test, plan_test; rejected submissions: 0.

### case_46 — PASS
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_460 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.

### case_461 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_462 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_463 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_464 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_465 — WARN
- WARN reasoning: a proposed test's decision rule does not state the 8% secondary limit.
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_466 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_467 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_468 — PASS
- source agent; 2 model turns; tools: get_limits, compute_value, compute_value; rejected submissions: 0.

### case_469 — PASS
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_47 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_470 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.

### case_471 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_472 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: compute_value, compute_value, compute_value, get_limits; rejected submissions: 0.

### case_473 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_474 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_477 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 18
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.
- decision: deviates from the baseline because: Request: "Seattle has two fixed Starbucks pickup bookings and can reserve only one... Book at most one complete block at its signed amount. No partial blocks." The baseline split budget across both ads with a partial $73 on ad_12; I book only ad_12's full $116 block..

### case_479 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_48 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_480 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_481 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_482 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_delivery, get_limits; rejected submissions: 0.

### case_483 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_484 — PASS
- source agent; 2 model turns; tools: get_limits, get_delivery, get_delivery; rejected submissions: 0.

### case_485 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits, get_peer_ads, get_creative, get_creative; rejected submissions: 0.

### case_486 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_487 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_488 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_49 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 45
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_490 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_491 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_492 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_494 — WARN
- WARN creative: the quoted line is not in ad_09's copy.
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_495 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_497 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_498 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_499 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_50 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_500 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_501 — WARN
- WARN creative: the quoted line is not in ad_64's copy.
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_502 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_503 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_505 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_507 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_510 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_512 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative; rejected submissions: 0.

### case_513 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_delivery, get_delivery; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks to fill the LA pickup slot with the inventory-approved product card. The baseline funds ad_102, but its single-serve Da Hong Pao artwork is excluded by the live placement sign-off (ad-limit_659), and the matching card ad_101 fails the 8% cancellation limit at 8.91%..

### case_514 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_515 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_516 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative; rejected submissions: 0.

### case_517 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_518 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 3 model turns; tools: compute_value, compute_value; rejected submissions: 1.
- decision: deviates from the baseline because: Request says "The reservations are full-budget alternatives... Use at most one", so the empty baseline is replaced by funding the single best net-value reservation, ad_127..

### case_519 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_52 — PASS
- source agent; 4 model turns; tools: get_ab_test, get_limits, get_creative, get_creative, get_delivery, get_delivery, get_delivery; rejected submissions: 0.

### case_520 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 13
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: Request says "Book at most one complete block at its signed amount. No partial blocks." Baseline funded both ad_12 and a partial $70 on ad_13; I book only the single complete ad_13 block at its signed $123..

### case_521 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_creative, get_creative; rejected submissions: 0.

### case_522 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_523 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request states "The shared cap covers ad_85 and ad_86 together. The shared cap published and effective on 2026-11-16 is $105." The baseline funds $70 + $50 = $120; the $105 combined cap reduces ad_86 from $50 to $35..

### case_525 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_delivery, get_delivery; rejected submissions: 0.

### case_526 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_528 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_529 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_531 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_532 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 3058, 3538, 4800
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.
- decision: deviates from the baseline because: The request directs value be calculated from the signed contribution per qualifying unit ($18 for ad_09, $25 for ad_11), which confirms both primaries; ranking by net value then funds ad_11's $125 block instead of leaving it unallocated..

### case_533 — PASS
- source agent; 4 model turns; tools: get_creative, get_creative, get_limits, get_delivery, get_delivery, get_peer_ads, get_creative, get_creative; rejected submissions: 0.

### case_534 — PASS
- source agent; 2 model turns; tools: get_delivery; rejected submissions: 0.

### case_535 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_536 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The signed handoff (ad-limit_849/850) states "The reminder placement requires the purple Payment Links title card to be readable. A checkout capture cannot fill this slot." Ad_205 is a talking-head plus checkout-capture video with no purple Payment Links title card, so it cannot fill the slot; ad_204 carries the readable purple title card and is funded instead..

### case_537 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_538 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_539 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_54 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 11
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says \"Book at most one complete block at its signed amount. No partial blocks.\" The baseline split $89 on ad_41 and $71 on ad_42; I book the single complete ad_41 block at $150..

### case_541 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_542 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_543 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery, get_creative; rejected submissions: 0.

### case_544 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_545 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_546 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_547 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.

### case_548 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery; rejected submissions: 0.

### case_55 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_550 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_551 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_creative, get_creative; rejected submissions: 0.

### case_552 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_553 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_554 — PASS
- source agent; 3 model turns; tools: get_delivery, get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_555 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_556 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_557 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_559 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_561 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_562 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_565 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_delivery, get_delivery, get_delivery; rejected submissions: 0.

### case_567 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_568 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_569 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request supplies signed contribution terms ($18/unit for ad_50, $25 for ad_51) and asks to maximize contribution from retained units, so on net value ad_51 ($4278.95, $4.65 per dollar) beats ad_50 ($3758.95, $4.08) and should be funded instead of leaving the block empty..

### case_57 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_570 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_571 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_572 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_573 — PASS
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_574 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_575 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative; rejected submissions: 0.

### case_576 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_577 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.

### case_578 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_delivery, get_delivery; rejected submissions: 0.

### case_579 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_58 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_580 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_581 — PASS
- source agent; 3 model turns; tools: get_creative, get_creative, get_limits, inspect_media, inspect_media; rejected submissions: 0.

### case_582 — PASS
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_584 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_585 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_586 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 19, 29
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says "Book at most one complete block at its signed amount. No partial blocks," so I book only the ad_75 block at its full $139 rather than the baseline's split of $73 on ad_76 plus a partial $82 on ad_75..

### case_587 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_588 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says to "Match the current handoff to the actual shoe still before choosing a budget plan"; the live signed handoff (ad-limit_934) reserves the black SKU placement for the all-black shoe, which is ad_218, not the baseline's white/navy ad_219..

### case_589 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.

### case_59 — PASS
- source agent; 3 model turns; tools: compute_value, compute_value, get_limits; rejected submissions: 1.
- decision: deviates from the baseline because: "choose the better economic booking inside the cancellation ceiling" and "Use at most one and leave the budget unallocated if neither offers positive net value." The request directs computing net value from the signed contribution terms, so the better of the two full-budget alternatives is funded rather than leaving money unallocated..

### case_590 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_591 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_592 — PASS
- source agent; 4 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_peer_ads, get_creative, get_creative, get_creative, plan_test, plan_test; rejected submissions: 0.

### case_593 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_595 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_596 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_delivery, get_delivery; rejected submissions: 0.

### case_597 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_598 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_599 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_60 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_600 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_601 — PASS
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_602 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_603 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_604 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery; rejected submissions: 0.

### case_605 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_606 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_607 — PASS
- source agent; 2 model turns; tools: get_delivery, get_creative, get_creative; rejected submissions: 0.

### case_608 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_609 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_61 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.

### case_610 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative; rejected submissions: 0.

### case_611 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_612 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_613 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_614 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks to "decide which current cut can run" under the live production sign-off; ad_23 is the animated-only card excluded by ad-limit_683, so only the compliant ad_21 is booked and the $19 baseline gave ad_23 stays unallocated..

### case_617 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_618 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_619 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_62 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_620 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_621 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_622 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_624 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_625 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says to compare the copy and artwork of both apparently eligible units to the signed conditions and reserve the one that can be booked; ad_76 alone uses Book Now and shows the exact E-Tech Electric trim in its artwork (ad-limit_692), so I fund ad_76 at its $128 cap instead of the baseline's ad_75..

### case_626 — PASS
- source agent; 2 model turns; tools: compute_value, compute_value; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks to project whole outcomes from each $160 reservation and book the full placement with the highest positive contribution, at most one: ad_81 nets $109.10 vs ad_82's $27.00..

### case_627 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_628 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.

### case_629 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_63 — WARN
- WARN reasoning: rationale numbers not found in the evidence: 15
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: Request: "Book at most one complete block at its signed amount. No partial blocks." The baseline split $83 partial on ad_28 plus $62 on ad_29; instead one full signed block on ad_28 at $131..

### case_631 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_632 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_634 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_635 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_638 — PASS
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_delivery, get_delivery, get_delivery; rejected submissions: 0.

### case_639 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request requires: "A rollout ad can use confirmed Panchvati copy with a creative that shows the correct location or displays no other store address. The storefront image must run in full because production is locked until after the deadline. No alternate artwork, crop, or text-only version is approved for this flight." Both arms share the storefront image, whose visible address is Waluj, Sambhajinagar, so no creative can go live and ad_188 cannot be funded..

### case_64 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_640 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_641 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_642 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 3 model turns; tools: get_ab_test, get_creative, get_creative, get_limits, get_delivery, get_delivery; rejected submissions: 1.

### case_643 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_delivery, get_delivery, get_limits; rejected submissions: 0.

### case_65 — PASS
- source agent; 2 model turns; tools: get_delivery, get_delivery; rejected submissions: 0.

### case_67 — PASS
- source agent; 2 model turns; tools: get_creative, get_creative, get_limits, get_delivery, get_delivery; rejected submissions: 0.

### case_68 — WARN
- WARN creative: the quoted line is not in ad_92's copy.
- source agent; 2 model turns; tools: get_peer_ads, get_delivery, get_creative, get_limits; rejected submissions: 0.

### case_70 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_71 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request asks "Which version can we buy" against the latest inventory note; the signed handoff (ad-limit_819) requires "forward-facing outdoor running footage with the training caption" and states "A fit-only side profile does not satisfy this placement." ad_201 played the side-profile fit window, so the buy shifts from the baseline's ad_201 to ad_200..

### case_72 — PASS
- source agent; 2 model turns; tools: get_delivery, get_peer_ads, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_73 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.

### case_74 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_75 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative; rejected submissions: 0.

### case_76 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_77 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_78 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_80 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_81 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_82 — PASS
- source agent; 3 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative, get_creative, get_creative; rejected submissions: 0.
- decision: deviates from the baseline because: The request states the shared cap published and effective on 2026-10-05 is $110 and covers ad_135 and ad_136 together. That forces the combined allocation to $110 instead of the baseline's $125, so ad_136 drops from $53 to $38..

### case_83 — PASS
- creative wording in the request but no creative recommendation (may be intended).
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_delivery, get_delivery; rejected submissions: 0.

### case_85 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative; rejected submissions: 0.

### case_86 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.

### case_87 — PASS
- source agent; 2 model turns; tools: get_limits; rejected submissions: 0.

### case_88 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_89 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_limits, get_creative, get_creative; rejected submissions: 0.

### case_90 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_91 — PASS
- source agent; 2 model turns; tools: get_limits, get_creative, get_creative, get_creative, get_creative, get_creative, get_creative, get_creative, plan_test; rejected submissions: 0.

### case_93 — PASS
- source agent; 2 model turns; tools: get_ab_test, get_creative, get_creative, get_limits; rejected submissions: 0.
- decision: deviates from the baseline because: The request says to \"Check the actual product image against the active inventory requirement\"; the live signed handoff clears the dark device hero and excludes the silver front-and-back render, so I fund ad_214 instead of the baseline's cheaper ad_215..

### case_94 — PASS
- source agent; 1 model turns; tools: none; rejected submissions: 0.

### case_99 — PASS
- source agent; 2 model turns; tools: get_delivery, get_limits; rejected submissions: 0.
