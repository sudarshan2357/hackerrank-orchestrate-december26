# Evaluation

Run: `output_v2.csv`, 500 of 500 scored cases. Deterministic checks E1-E8 recompute budget, eligibility, scope caps, ad limits, secondary limit, primary evidence and the date cutoff from the raw dataset (see code/evaluation/main.py). FLAG marks questions that restrict markets or define their own booking options; the LLM judge reviews those first. CHECK (needs review) marks cases where the planner skipped a parsed condition whose number is not in its own quote, or (E9) where a question sentence with a constraint signal is quoted by no parsed condition.

Summary: PASS 340, REVIEW 160, FAIL 0. Flagged: 156. Needs review (CHECK): 16. LLM judge verdicts: 156.

| case_id | verdict | deterministic checks | flags | judge |
|---|---|---|---|---|
| case_36 | REVIEW | E1-E8 pass | question defines booking options | consistent: The rationale correctly identifies ad_09 as the higher-value product based on the provided signed contribution terms of $22 for ad_09 and $25 for ad_11, though the rationale incorrectly states ad_11 was ranked lower despite having a higher contribution per unit. |
| case_37 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets of Colorado and Texas within their respective caps. |
| case_38 | PASS | E1-E8 pass |  |  |
| case_41 | PASS | E1-E8 pass |  |  |
| case_43 | PASS | E1-E8 pass |  |  |
| case_44 | REVIEW | E1-E8 pass | question defines booking options | consistent: The rationale correctly identifies ad_50 as the product to lead based on the provided signed contribution terms of $22 for ad_50 and $25 for ad_51, though the rationale incorrectly states ad_51 was ranked lower despite having a higher contribution per unit. |
| case_46 | PASS | E1-E8 pass |  |  |
| case_47 | PASS | E1-E8 pass |  |  |
| case_48 | PASS | E1-E8 pass |  |  |
| case_49 | PASS | E1-E8 pass |  |  |
| case_50 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan reserves the rollout in the requested markets of New York City and Chicago within the specified budget. |
| case_52 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the Nashik market as requested and adheres to the storefront artwork clearance requirements. |
| case_54 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan allocates the budget to the eligible California market and adheres to the booking constraints defined in the question. |
| case_55 | PASS | E1-E8 pass |  |  |
| case_57 | PASS | E1-E8 pass |  |  |
| case_58 | PASS | E1-E8 pass |  |  |
| case_59 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan selects one eligible Los Angeles booking within the budget and correctly excludes the ineligible Ho Chi Minh City scope. |
| case_60 | PASS | E1-E8 pass |  |  |
| case_61 | REVIEW | needs review: parsed condition 0 skipped (secondary_limit: percent 5.0 not in its own quote) |  |  |
| case_62 | PASS | E1-E8 pass |  |  |
| case_63 | REVIEW | needs review: E9 no parsed condition quotes "Use the signed block quotes and keep the household transfer-failure ceiling." | question defines booking options | consistent: The plan funds one complete block in the eligible Dallas–Fort Worth market and correctly excludes the ineligible Monterrey scope. |
| case_64 | PASS | E1-E8 pass |  |  |
| case_65 | PASS | E1-E8 pass |  |  |
| case_67 | PASS | E1-E8 pass |  |  |
| case_68 | PASS | E1-E8 pass |  |  |
| case_70 | PASS | E1-E8 pass |  |  |
| case_71 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the eligible California placement and adheres to the market restrictions defined in the question. |
| case_72 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the eligible Hyderabad market and correctly excludes the ineligible Pune scope. |
| case_73 | PASS | E1-E8 pass |  |  |
| case_74 | PASS | E1-E8 pass |  |  |
| case_75 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the Northeast market as allowed by the question and scope eligibility. |
| case_76 | PASS | E1-E8 pass |  |  |
| case_77 | PASS | E1-E8 pass |  |  |
| case_78 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options | consistent: The plan funds only the California market as allowed by the question and scope eligibility. |
| case_80 | PASS | E1-E8 pass |  |  |
| case_81 | PASS | E1-E8 pass |  |  |
| case_82 | PASS | E1-E8 pass |  |  |
| case_83 | PASS | E1-E8 pass |  |  |
| case_85 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the Colorado market as allowed by the question and scope eligibility. |
| case_86 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the Northeast market as allowed by the question and scope eligibility. |
| case_87 | PASS | E1-E8 pass |  |  |
| case_88 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates budget to both New York City and Chicago as requested, staying within the individual scope caps. |
| case_89 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the Mumbai market as requested. |
| case_90 | PASS | E1-E8 pass |  |  |
| case_91 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the approved rollout placements in US Eastern and US Pacific within their applicable caps. |
| case_93 | REVIEW | E1-E8 pass | question restricts markets | concern: The rationale claims ad_215 is funded to meet the objective, but the visible ad limits explicitly state the dark device hero is the version cleared, while the question requires checking the actual product image against the active inventory requirement. |
| case_94 | PASS | E1-E8 pass |  |  |
| case_99 | PASS | E1-E8 pass |  |  |
| case_100 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan splits the $160 budget across the two approved markets, Northeast and Midwest, within their respective caps. |
| case_101 | PASS | E1-E8 pass |  |  |
| case_102 | PASS | E1-E8 pass |  |  |
| case_103 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Northeast market for the requested slot. |
| case_106 | PASS | E1-E8 pass |  |  |
| case_107 | PASS | E1-E8 pass |  |  |
| case_109 | PASS | E1-E8 pass |  |  |
| case_111 | PASS | E1-E8 pass |  |  |
| case_112 | PASS | E1-E8 pass |  |  |
| case_113 | REVIEW | E1-E8 pass | question defines booking options | concern: The plan fails to assess a separate test slot in US Eastern as required by the question, as it only allocates budget to the rollout placements. |
| case_114 | PASS | E1-E8 pass |  |  |
| case_115 | PASS | E1-E8 pass |  |  |
| case_116 | PASS | E1-E8 pass |  |  |
| case_117 | PASS | E1-E8 pass |  |  |
| case_118 | PASS | E1-E8 pass |  |  |
| case_119 | PASS | E1-E8 pass |  |  |
| case_121 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan funds the approved rollout placements in California and New York and includes a test slot in California using the remaining budget. |
| case_122 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the approved rollout placements in Los Angeles and Orange County and assesses a separate test slot in Los Angeles using the balance. |
| case_123 | PASS | E1-E8 pass |  |  |
| case_124 | PASS | E1-E8 pass |  |  |
| case_126 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan reserves one workspace creative in the Northeast market as required and excludes the ineligible West Coast market. |
| case_127 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan reserves the placement in Dallas–Fort Worth as required and excludes the ineligible Houston market. |
| case_128 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Twin Cities market as required by the question. |
| case_129 | PASS | E1-E8 pass |  |  |
| case_131 | PASS | E1-E8 pass |  |  |
| case_132 | PASS | E1-E8 pass |  |  |
| case_133 | PASS | E1-E8 pass |  |  |
| case_134 | PASS | E1-E8 pass |  |  |
| case_135 | PASS | E1-E8 pass |  |  |
| case_138 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the supported London and West Midlands rollout as requested. |
| case_139 | PASS | E1-E8 pass |  |  |
| case_140 | PASS | E1-E8 pass |  |  |
| case_141 | PASS | E1-E8 pass |  |  |
| case_142 | PASS | E1-E8 pass |  |  |
| case_143 | PASS | E1-E8 pass |  |  |
| case_145 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options | consistent: The plan books one Air Monarch IV media block within the California market as defined by the question. |
| case_147 | PASS | E1-E8 pass |  |  |
| case_148 | PASS | E1-E8 pass |  |  |
| case_149 | PASS | E1-E8 pass |  |  |
| case_150 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds approved markets Northeast and Midwest within their respective caps. |
| case_151 | PASS | E1-E8 pass |  |  |
| case_152 | PASS | E1-E8 pass |  |  |
| case_153 | REVIEW | needs review: E9 no parsed condition quotes "Assess a separate test slot in Northeast using the balance after those rollout allocations." | question restricts markets | consistent: The plan funds the approved rollout placements in Northeast and West Coast up to their applicable caps. |
| case_155 | PASS | E1-E8 pass |  |  |
| case_156 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets of Twin Cities and Chicago within the specified budget. |
| case_157 | PASS | E1-E8 pass |  |  |
| case_158 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan allocates the full $155 block to the eligible scope in New York as requested. |
| case_160 | PASS | E1-E8 pass |  |  |
| case_161 | PASS | E1-E8 pass |  |  |
| case_162 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the Greater London market and adheres to the signed creative conditions. |
| case_164 | PASS | E1-E8 pass |  |  |
| case_165 | PASS | E1-E8 pass |  |  |
| case_166 | PASS | E1-E8 pass |  |  |
| case_168 | PASS | E1-E8 pass |  |  |
| case_169 | PASS | E1-E8 pass |  |  |
| case_170 | PASS | E1-E8 pass |  |  |
| case_171 | PASS | E1-E8 pass |  |  |
| case_172 | PASS | E1-E8 pass |  |  |
| case_173 | PASS | E1-E8 pass |  |  |
| case_175 | PASS | E1-E8 pass |  |  |
| case_176 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible California market within the budget limit. |
| case_177 | PASS | E1-E8 pass |  |  |
| case_178 | PASS | E1-E8 pass |  |  |
| case_179 | PASS | E1-E8 pass |  |  |
| case_180 | PASS | E1-E8 pass |  |  |
| case_182 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options | concern: The question requires assessing a separate test slot in Northeast using the balance, but the plan leaves $63 unallocated instead of utilizing it for the requested comparison. |
| case_183 | PASS | E1-E8 pass |  |  |
| case_184 | PASS | E1-E8 pass |  |  |
| case_188 | PASS | E1-E8 pass |  |  |
| case_189 | PASS | E1-E8 pass |  |  |
| case_190 | PASS | E1-E8 pass |  |  |
| case_191 | PASS | E1-E8 pass |  |  |
| case_192 | PASS | E1-E8 pass |  |  |
| case_193 | PASS | E1-E8 pass |  |  |
| case_195 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets (Northeast and Midwest) within the specified budget. |
| case_196 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Atlanta market and excludes the ineligible Chicago market. |
| case_197 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options | consistent: The plan books exactly one complete block at its signed amount as required by the question. |
| case_198 | PASS | E1-E8 pass |  |  |
| case_199 | PASS | E1-E8 pass |  |  |
| case_200 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Atlanta market and excludes the ineligible Chicago market. |
| case_201 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets (California and Texas) and respects the individual market caps. |
| case_202 | PASS | E1-E8 pass |  |  |
| case_205 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the two approved markets and respects the budget and spend limits. |
| case_207 | PASS | E1-E8 pass |  |  |
| case_208 | PASS | E1-E8 pass |  |  |
| case_209 | REVIEW | needs review: parsed condition 1 skipped (booking_options: count 1 not in its own quote) | question restricts markets, question defines booking options | consistent: The plan funds only the Northeast market and excludes the ineligible Singapore market. |
| case_210 | PASS | E1-E8 pass |  |  |
| case_211 | PASS | E1-E8 pass |  |  |
| case_212 | REVIEW | E1-E8 pass | question restricts markets | concern: The rationale claims to fulfill the 155 USD budget, but the plan only allocates 112 USD, leaving 43 USD unallocated despite the question asking how to spend the budget. |
| case_213 | PASS | E1-E8 pass |  |  |
| case_214 | PASS | E1-E8 pass |  |  |
| case_215 | PASS | E1-E8 pass |  |  |
| case_216 | PASS | E1-E8 pass |  |  |
| case_217 | PASS | E1-E8 pass |  |  |
| case_218 | PASS | E1-E8 pass |  |  |
| case_219 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan funds only the eligible Seattle market and excludes the ineligible Boston and Seattle scopes. |
| case_221 | PASS | E1-E8 pass |  |  |
| case_222 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Northeast market and excludes the ineligible Midwest market. |
| case_224 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates the $130 budget across the two approved markets and the rationale correctly explains why ad_99 is excluded and why the creative comparison is not yet active. |
| case_225 | PASS | E1-E8 pass |  |  |
| case_226 | PASS | E1-E8 pass |  |  |
| case_227 | PASS | E1-E8 pass |  |  |
| case_228 | PASS | E1-E8 pass |  |  |
| case_229 | PASS | E1-E8 pass |  |  |
| case_231 | PASS | E1-E8 pass |  |  |
| case_232 | PASS | E1-E8 pass |  |  |
| case_233 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the rollout placements up to their caps and the rationale correctly identifies that the remaining balance is insufficient to meet the $32 minimum per arm required for a test. |
| case_234 | PASS | E1-E8 pass |  |  |
| case_235 | PASS | E1-E8 pass |  |  |
| case_236 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan books the single available pickup slot in Seattle as requested and the rationale explains the selection based on the objective and eligibility. |
| case_237 | REVIEW | needs review: parsed condition 3 skipped (outcome_definition: count 1.0 not in its own quote) | question restricts markets | consistent: The plan allocates the full budget to the correct market and the rationale confirms the selection of the silent graphic cut as required by the production note. |
| case_238 | PASS | E1-E8 pass |  |  |
| case_240 | PASS | E1-E8 pass |  |  |
| case_241 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the single guide placement for the US market and the rationale correctly identifies the approved general edition asset as required by the signed handoff. |
| case_242 | PASS | E1-E8 pass |  |  |
| case_243 | PASS | E1-E8 pass |  |  |
| case_244 | PASS | E1-E8 pass |  |  |
| case_245 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan funds only the Mumbai market, which is the only eligible market defined in the question. |
| case_246 | PASS | E1-E8 pass |  |  |
| case_247 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan books one complete block at its signed amount of $107, which is within the $120 budget and adheres to the 'no partial blocks' condition. |
| case_249 | PASS | E1-E8 pass |  |  |
| case_250 | PASS | E1-E8 pass |  |  |
| case_251 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the Northeast market, which is the only eligible market defined in the question. |
| case_253 | PASS | E1-E8 pass |  |  |
| case_254 | PASS | E1-E8 pass |  |  |
| case_255 | PASS | E1-E8 pass |  |  |
| case_256 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets of Hyderabad and Pune within their respective cap limits. |
| case_257 | PASS | E1-E8 pass |  |  |
| case_258 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets of US Eastern and US Pacific within their respective cap limits. |
| case_260 | PASS | E1-E8 pass |  |  |
| case_261 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates budget to eligible scopes in New York City and Chicago as requested. |
| case_263 | PASS | E1-E8 pass |  |  |
| case_264 | PASS | E1-E8 pass |  |  |
| case_265 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates budget to eligible scopes in Mumbai and Delhi NCR as requested. |
| case_266 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates budget to eligible scopes in the Northeast and West Coast as requested. |
| case_267 | PASS | E1-E8 pass |  |  |
| case_268 | PASS | E1-E8 pass |  |  |
| case_270 | PASS | E1-E8 pass |  |  |
| case_272 | PASS | E1-E8 pass |  |  |
| case_273 | PASS | E1-E8 pass |  |  |
| case_274 | PASS | E1-E8 pass |  |  |
| case_275 | PASS | E1-E8 pass |  |  |
| case_276 | PASS | E1-E8 pass |  |  |
| case_277 | PASS | E1-E8 pass |  |  |
| case_281 | PASS | E1-E8 pass |  |  |
| case_282 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan uses one of the full-budget alternatives as requested. |
| case_283 | PASS | E1-E8 pass |  |  |
| case_285 | PASS | E1-E8 pass |  |  |
| case_287 | PASS | E1-E8 pass |  |  |
| case_288 | PASS | E1-E8 pass |  |  |
| case_289 | PASS | E1-E8 pass |  |  |
| case_290 | PASS | E1-E8 pass |  |  |
| case_291 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan uses one of the full-budget alternatives as requested. |
| case_293 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options | concern: The plan allocates $62 to ad_13 and $58 to ad_12, which violates the requirement to buy fixed booking options (Seattle video $60, Boston text $60, or the two-market bundle) and exceeds the $60 limit for ad_13 in the Seattle scope. |
| case_294 | PASS | E1-E8 pass |  |  |
| case_295 | PASS | E1-E8 pass |  |  |
| case_296 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan funds the allowed market and stays within the $155 budget for the requested block. |
| case_297 | PASS | E1-E8 pass |  |  |
| case_298 | PASS | E1-E8 pass |  |  |
| case_299 | PASS | E1-E8 pass |  |  |
| case_300 | PASS | E1-E8 pass |  |  |
| case_302 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible California market and respects the budget. |
| case_303 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the allowed Mumbai market and stays within the $150 budget. |
| case_304 | PASS | E1-E8 pass |  |  |
| case_305 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan funds the allowed New York City market and stays within the $120 budget. |
| case_306 | PASS | E1-E8 pass |  |  |
| case_307 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan correctly identifies the eligible market and adheres to the constraint of booking at most one complete block at its signed amount. |
| case_308 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan selects the eligible market and adheres to the constraint of booking at most one complete block at its signed amount. |
| case_309 | PASS | E1-E8 pass |  |  |
| case_311 | PASS | E1-E8 pass |  |  |
| case_312 | PASS | E1-E8 pass |  |  |
| case_313 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates the budget across the two approved markets and addresses the creative comparison by noting it is awaiting approval. |
| case_314 | PASS | E1-E8 pass |  |  |
| case_315 | PASS | E1-E8 pass |  |  |
| case_316 | PASS | E1-E8 pass |  |  |
| case_317 | PASS | E1-E8 pass |  |  |
| case_318 | PASS | E1-E8 pass |  |  |
| case_319 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates the budget across the two approved markets and addresses the creative comparison by noting it is awaiting approval. |
| case_320 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates the budget across the two approved markets and addresses the creative comparison by noting it is awaiting approval. |
| case_322 | PASS | E1-E8 pass |  |  |
| case_323 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible New York City market as requested. |
| case_325 | PASS | E1-E8 pass |  |  |
| case_326 | PASS | E1-E8 pass |  |  |
| case_327 | PASS | E1-E8 pass |  |  |
| case_328 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates budget across the two approved markets, California and Florida, within the specified budget. |
| case_329 | PASS | E1-E8 pass |  |  |
| case_330 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets of Greater London and West Midlands within their respective caps. |
| case_331 | PASS | E1-E8 pass |  |  |
| case_332 | PASS | E1-E8 pass |  |  |
| case_333 | PASS | E1-E8 pass |  |  |
| case_334 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets of Greater London and West Midlands within their respective caps. |
| case_335 | PASS | E1-E8 pass |  |  |
| case_336 | PASS | E1-E8 pass |  |  |
| case_337 | PASS | E1-E8 pass |  |  |
| case_339 | PASS | E1-E8 pass |  |  |
| case_340 | PASS | E1-E8 pass |  |  |
| case_342 | PASS | E1-E8 pass |  |  |
| case_343 | REVIEW | needs review: parsed condition 7 skipped (secondary_limit: percent 10 not in its own quote) | question restricts markets, question defines booking options | consistent: The plan funds only the Atlanta market and uses one of the full-budget reservation alternatives as requested. |
| case_346 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options | consistent: The plan funds only the California market as requested. |
| case_347 | PASS | E1-E8 pass |  |  |
| case_348 | PASS | E1-E8 pass |  |  |
| case_349 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the United States market as requested. |
| case_350 | PASS | E1-E8 pass |  |  |
| case_351 | PASS | E1-E8 pass |  |  |
| case_352 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the Dallas–Fort Worth and Houston markets as requested. |
| case_353 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved US Eastern and US Pacific markets. |
| case_354 | PASS | E1-E8 pass |  |  |
| case_355 | PASS | E1-E8 pass |  |  |
| case_358 | REVIEW | needs review: parsed condition 1 skipped (secondary_limit: percent 82 not in its own quote) |  |  |
| case_359 | PASS | E1-E8 pass |  |  |
| case_360 | PASS | E1-E8 pass |  |  |
| case_361 | PASS | E1-E8 pass |  |  |
| case_362 | PASS | E1-E8 pass |  |  |
| case_364 | PASS | E1-E8 pass |  |  |
| case_365 | PASS | E1-E8 pass |  |  |
| case_366 | PASS | E1-E8 pass |  |  |
| case_367 | PASS | E1-E8 pass |  |  |
| case_370 | PASS | E1-E8 pass |  |  |
| case_371 | REVIEW | needs review: E9 no parsed condition quotes "Suggest one idea from the peer creative and cite the detail that inspired it." |  |  |
| case_372 | PASS | E1-E8 pass |  |  |
| case_374 | PASS | E1-E8 pass |  |  |
| case_375 | PASS | E1-E8 pass |  |  |
| case_376 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the US Eastern market as requested. |
| case_377 | PASS | E1-E8 pass |  |  |
| case_378 | PASS | E1-E8 pass |  |  |
| case_379 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Northeast market scope. |
| case_380 | PASS | E1-E8 pass |  |  |
| case_382 | REVIEW | needs review: E9 no parsed condition quotes "The first-attempt floor and the zero-misroute requirement apply separately." | question restricts markets | consistent: The plan funds only the eligible US Eastern market scope. |
| case_383 | PASS | E1-E8 pass |  |  |
| case_384 | PASS | E1-E8 pass |  |  |
| case_385 | PASS | E1-E8 pass |  |  |
| case_386 | PASS | E1-E8 pass |  |  |
| case_387 | PASS | E1-E8 pass |  |  |
| case_388 | PASS | E1-E8 pass |  |  |
| case_389 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Northeast market scope. |
| case_390 | PASS | E1-E8 pass |  |  |
| case_391 | PASS | E1-E8 pass |  |  |
| case_392 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only eligible scopes within the United States and Canada markets. |
| case_393 | PASS | E1-E8 pass |  |  |
| case_394 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Seattle instagram_feed scope. |
| case_395 | PASS | E1-E8 pass |  |  |
| case_396 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets and respects the individual ad caps provided in the visible_ad_limits. |
| case_397 | PASS | E1-E8 pass |  |  |
| case_398 | PASS | E1-E8 pass |  |  |
| case_399 | REVIEW | needs review: parsed condition 3 skipped (outcome_value: amount_usd 42.0 not in its own quote) | question restricts markets | consistent: The plan funds only the eligible New York market and respects the total budget constraint. |
| case_400 | PASS | E1-E8 pass |  |  |
| case_401 | PASS | E1-E8 pass |  |  |
| case_402 | REVIEW | E1-E8 pass | question restricts markets | concern: The plan allocates $52 to ad_67, which exceeds the signed spend clearance of $52 for the current period, and the total allocation does not utilize the full $145 budget. |
| case_404 | REVIEW | E1-E8 pass | question restricts markets | concern: The plan allocates $87 to ad_67, which exceeds the signed spend clearance of $67 for that specific placement. |
| case_406 | PASS | E1-E8 pass |  |  |
| case_407 | PASS | E1-E8 pass |  |  |
| case_408 | PASS | E1-E8 pass |  |  |
| case_409 | PASS | E1-E8 pass |  |  |
| case_411 | PASS | E1-E8 pass |  |  |
| case_412 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options | consistent: The plan books exactly one version of the ad for Seattle as required by the question. |
| case_413 | PASS | E1-E8 pass |  |  |
| case_414 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved rollout placements in California and New York within their applicable caps. |
| case_415 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Greater London market as requested. |
| case_416 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the US Eastern and US Pacific markets which are the only scopes provided. |
| case_417 | PASS | E1-E8 pass |  |  |
| case_418 | PASS | E1-E8 pass |  |  |
| case_419 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved New York City and Chicago markets within their respective caps. |
| case_421 | PASS | E1-E8 pass |  |  |
| case_422 | PASS | E1-E8 pass |  |  |
| case_423 | PASS | E1-E8 pass |  |  |
| case_424 | PASS | E1-E8 pass |  |  |
| case_425 | PASS | E1-E8 pass |  |  |
| case_426 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan reserves the eligible London and West Midlands placements as requested. |
| case_427 | PASS | E1-E8 pass |  |  |
| case_429 | REVIEW | needs review: E9 no parsed condition quotes "Spend only if both safety checks pass."; needs review: E9 no parsed condition quotes "The first-attempt floor and the zero-misroute requirement apply separately." | question restricts markets | consistent: The rationale correctly identifies that no ads meet the first-attempt routing requirement of at least 94% and explains the exclusion of ineligible scopes. |
| case_430 | REVIEW | needs review: E9 no parsed condition quotes "The latest performance deck credits one creative for fulfilled featured multipack orders." | question restricts markets | consistent: The plan funds only the eligible markets Greater London and West Midlands within their respective caps. |
| case_431 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible United States market and correctly excludes the ineligible Berlin market. |
| case_432 | PASS | E1-E8 pass |  |  |
| case_433 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan funds only the eligible United States facebook_feed scope and respects the cap. |
| case_434 | PASS | E1-E8 pass |  |  |
| case_435 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Atlanta market and respects the cap. |
| case_436 | PASS | E1-E8 pass |  |  |
| case_437 | PASS | E1-E8 pass |  |  |
| case_438 | PASS | E1-E8 pass |  |  |
| case_440 | REVIEW | needs review: parsed condition 7 skipped (secondary_limit: percent 10 not in its own quote); needs review: E9 no parsed condition quotes "The Dallas–Fort Worth AT&T team has competing activation windows and wants the higher completed-hous" | question defines booking options | consistent: The plan books exactly one complete block at its signed amount of $138 as required. |
| case_441 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets within their respective caps. |
| case_442 | REVIEW | needs review: parsed condition 2 skipped (booking_options: count 1 not in its own quote); needs review: parsed condition 4 skipped (booking_options: count 1 not in its own quote); needs review: parsed condition 5 skipped (booking_options: count 1 not in its own quote); needs review: E9 no parsed condition quotes "The signed media plan offers three fixed booking options."; needs review: E9 no parsed condition quotes "The bundle projects 1 uninstall from 12 Seattle installs and 1 from 18 Boston installs."; needs review: E9 no parsed condition quotes "The bundle overlaps both standalone buys." | question restricts markets, question defines booking options | concern: The question defines three fixed booking options and requires buying each at most once, but the plan ignores these options and instead allocates arbitrary amounts to individual scopes. |
| case_443 | PASS | E1-E8 pass |  |  |
| case_444 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets within their respective caps. |
| case_446 | REVIEW | E1-E8 pass | question restricts markets | concern: The question requires a test slot in Los Angeles with at least $27 of media per arm, but the plan fails to include this test slot. |
| case_447 | PASS | E1-E8 pass |  |  |
| case_448 | PASS | E1-E8 pass |  |  |
| case_449 | PASS | E1-E8 pass |  |  |
| case_450 | PASS | E1-E8 pass |  |  |
| case_451 | PASS | E1-E8 pass |  |  |
| case_452 | PASS | E1-E8 pass |  |  |
| case_453 | PASS | E1-E8 pass |  |  |
| case_454 | PASS | E1-E8 pass |  |  |
| case_455 | PASS | E1-E8 pass |  |  |
| case_456 | PASS | E1-E8 pass |  |  |
| case_457 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Nashik market and respects the storefront artwork clearance requirements. |
| case_458 | PASS | E1-E8 pass |  |  |
| case_459 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible United States scope and respects the budget constraints. |
| case_460 | PASS | E1-E8 pass |  |  |
| case_461 | PASS | E1-E8 pass |  |  |
| case_462 | PASS | E1-E8 pass |  |  |
| case_463 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only approved markets and respects the individual scope caps. |
| case_464 | PASS | E1-E8 pass |  |  |
| case_465 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan splits the budget across the two approved markets and adheres to the signed spend clearances. |
| case_466 | REVIEW | needs review: parsed condition 2 skipped (secondary_limit: percent 0.06000000000000001 not in its own quote) |  |  |
| case_467 | PASS | E1-E8 pass |  |  |
| case_468 | PASS | E1-E8 pass |  |  |
| case_469 | PASS | E1-E8 pass |  |  |
| case_470 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan correctly leaves the budget unallocated as the reservations do not offer positive net value. |
| case_471 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Mumbai market scope. |
| case_472 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved Northeast and Midwest markets within their respective caps. |
| case_473 | PASS | E1-E8 pass |  |  |
| case_474 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible New York market scope. |
| case_477 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options | concern: The rationale claims ad_12 is the best option, but the metrics show ad_13 in scope_568 has higher outcomes (253 vs 187) and meets the secondary rate eligibility. |
| case_479 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible California market scope. |
| case_480 | PASS | E1-E8 pass |  |  |
| case_481 | PASS | E1-E8 pass |  |  |
| case_482 | PASS | E1-E8 pass |  |  |
| case_483 | PASS | E1-E8 pass |  |  |
| case_484 | PASS | E1-E8 pass |  |  |
| case_485 | PASS | E1-E8 pass |  |  |
| case_486 | PASS | E1-E8 pass |  |  |
| case_487 | PASS | E1-E8 pass |  |  |
| case_488 | PASS | E1-E8 pass |  |  |
| case_490 | REVIEW | E1-E8 pass | question restricts markets | concern: The rationale fails to specify the comparison or justify switching as requested, and the plan does not include the required separate test slot in Greater London. |
| case_491 | PASS | E1-E8 pass |  |  |
| case_492 | PASS | E1-E8 pass |  |  |
| case_494 | PASS | E1-E8 pass |  |  |
| case_495 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan respects the shared cap of $120 and funds only the approved markets. |
| case_497 | PASS | E1-E8 pass |  |  |
| case_498 | PASS | E1-E8 pass |  |  |
| case_499 | PASS | E1-E8 pass |  |  |
| case_500 | PASS | E1-E8 pass |  |  |
| case_501 | PASS | E1-E8 pass |  |  |
| case_502 | PASS | E1-E8 pass |  |  |
| case_503 | PASS | E1-E8 pass |  |  |
| case_505 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets within their respective caps. |
| case_507 | PASS | E1-E8 pass |  |  |
| case_510 | PASS | E1-E8 pass |  |  |
| case_512 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets within their respective caps. |
| case_513 | PASS | E1-E8 pass |  |  |
| case_514 | PASS | E1-E8 pass |  |  |
| case_515 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan respects the shared cap of $150 and funds only the approved markets. |
| case_516 | PASS | E1-E8 pass |  |  |
| case_517 | PASS | E1-E8 pass |  |  |
| case_518 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan funds only the eligible Northeast market and respects the budget constraints. |
| case_519 | PASS | E1-E8 pass |  |  |
| case_520 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan books one complete block of $123, which is within the $130 budget and respects the no partial blocks condition. |
| case_521 | PASS | E1-E8 pass |  |  |
| case_522 | PASS | E1-E8 pass |  |  |
| case_523 | PASS | E1-E8 pass |  |  |
| case_525 | PASS | E1-E8 pass |  |  |
| case_526 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved Colorado and Texas markets within their respective caps. |
| case_528 | PASS | E1-E8 pass |  |  |
| case_529 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved California and New York markets within their respective caps. |
| case_531 | PASS | E1-E8 pass |  |  |
| case_532 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan books the single allowed $125 block for the product with the higher signed contribution per unit. |
| case_533 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the two approved markets (California and Texas) and respects the total budget of $160. |
| case_534 | PASS | E1-E8 pass |  |  |
| case_535 | PASS | E1-E8 pass |  |  |
| case_536 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the US Eastern market as requested and adheres to the $140 budget. |
| case_537 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the approved markets (Northeast and West Coast) within the available cap room for each. |
| case_538 | PASS | E1-E8 pass |  |  |
| case_539 | PASS | E1-E8 pass |  |  |
| case_541 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible Northeast scope for the GitHub exercise within the $130 budget. |
| case_542 | PASS | E1-E8 pass |  |  |
| case_543 | PASS | E1-E8 pass |  |  |
| case_544 | PASS | E1-E8 pass |  |  |
| case_545 | PASS | E1-E8 pass |  |  |
| case_546 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the approved markets (Dallas–Fort Worth and Houston) within the specified cap room for each. |
| case_547 | PASS | E1-E8 pass |  |  |
| case_548 | PASS | E1-E8 pass |  |  |
| case_550 | PASS | E1-E8 pass |  |  |
| case_551 | PASS | E1-E8 pass |  |  |
| case_552 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only approved markets and respects the budget and scope caps. |
| case_553 | PASS | E1-E8 pass |  |  |
| case_554 | PASS | E1-E8 pass |  |  |
| case_555 | PASS | E1-E8 pass |  |  |
| case_556 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only approved markets and respects the budget and scope caps. |
| case_557 | PASS | E1-E8 pass |  |  |
| case_559 | PASS | E1-E8 pass |  |  |
| case_561 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible market in Greater London and respects the budget. |
| case_562 | PASS | E1-E8 pass |  |  |
| case_565 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible market in Texas and respects the budget. |
| case_567 | PASS | E1-E8 pass |  |  |
| case_568 | PASS | E1-E8 pass |  |  |
| case_569 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan books the allowed $125 block for the specified product to maximize contribution. |
| case_570 | REVIEW | E1-E8 pass | question restricts markets | concern: The rationale fails to address the question's requirement to confirm which current version meets the signed placement note and to suggest one wording change. |
| case_571 | PASS | E1-E8 pass |  |  |
| case_572 | PASS | E1-E8 pass |  |  |
| case_573 | PASS | E1-E8 pass |  |  |
| case_574 | PASS | E1-E8 pass |  |  |
| case_575 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets and respects the available room in each. |
| case_576 | PASS | E1-E8 pass |  |  |
| case_577 | PASS | E1-E8 pass |  |  |
| case_578 | PASS | E1-E8 pass |  |  |
| case_579 | REVIEW | E1-E8 pass | question restricts markets | concern: The rationale fails to explain the completed comparison of the two thumbnails or propose a clean audience-message test as requested. |
| case_580 | PASS | E1-E8 pass |  |  |
| case_581 | PASS | E1-E8 pass |  |  |
| case_582 | PASS | E1-E8 pass |  |  |
| case_584 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets and respects the available room in each. |
| case_585 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets and respects the available room in each. |
| case_586 | REVIEW | needs review: E9 no parsed condition quotes "No partial blocks." | question defines booking options | concern: The question requires booking at most one complete block at its signed amount, but the plan allocates $139 while the signed limit for ad_75 is $139, yet the rationale fails to confirm the calculation of the projected count as requested. |
| case_587 | PASS | E1-E8 pass |  |  |
| case_588 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan funds only the eligible California scope and respects the cap. |
| case_589 | PASS | E1-E8 pass |  |  |
| case_590 | PASS | E1-E8 pass |  |  |
| case_591 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible markets within their respective caps. |
| case_592 | REVIEW | E1-E8 pass | question restricts markets | concern: The question requires assessing a separate test slot in Greater London using the balance after rollout allocations, but the plan leaves $57 unallocated instead of funding the required test. |
| case_593 | PASS | E1-E8 pass |  |  |
| case_595 | PASS | E1-E8 pass |  |  |
| case_596 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the eligible California scope within the budget. |
| case_597 | PASS | E1-E8 pass |  |  |
| case_598 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the approved rollout placements in Mumbai and Delhi NCR up to their applicable caps as requested. |
| case_599 | PASS | E1-E8 pass |  |  |
| case_600 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan allocates the $140 budget across the two approved markets for eligible attributed first app opens. |
| case_601 | PASS | E1-E8 pass |  |  |
| case_602 | PASS | E1-E8 pass |  |  |
| case_603 | PASS | E1-E8 pass |  |  |
| case_604 | PASS | E1-E8 pass |  |  |
| case_605 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan uses the available room in each approved market where delivery-level results support it for fulfilled featured multipack orders. |
| case_606 | PASS | E1-E8 pass |  |  |
| case_607 | PASS | E1-E8 pass |  |  |
| case_608 | PASS | E1-E8 pass |  |  |
| case_609 | PASS | E1-E8 pass |  |  |
| case_610 | PASS | E1-E8 pass |  |  |
| case_611 | PASS | E1-E8 pass |  |  |
| case_612 | PASS | E1-E8 pass |  |  |
| case_613 | PASS | E1-E8 pass |  |  |
| case_614 | PASS | E1-E8 pass |  |  |
| case_617 | PASS | E1-E8 pass |  |  |
| case_618 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan splits the $160 budget across the two approved markets for retained Fold8 switcher orders. |
| case_619 | PASS | E1-E8 pass |  |  |
| case_620 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds the approved markets for eligible attributed first app opens using the available room. |
| case_621 | PASS | E1-E8 pass |  |  |
| case_622 | PASS | E1-E8 pass |  |  |
| case_624 | PASS | E1-E8 pass |  |  |
| case_625 | PASS | E1-E8 pass |  |  |
| case_626 | REVIEW | E1-E8 pass | question defines booking options | consistent: The plan funds only the Atlanta market, which is the only eligible market defined in the question. |
| case_627 | PASS | E1-E8 pass |  |  |
| case_628 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets of Atlanta and Chicago. |
| case_629 | PASS | E1-E8 pass |  |  |
| case_631 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the approved markets of Colorado and Texas. |
| case_632 | PASS | E1-E8 pass |  |  |
| case_634 | PASS | E1-E8 pass |  |  |
| case_635 | PASS | E1-E8 pass |  |  |
| case_638 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the Nashik market, which is the only eligible market defined in the question. |
| case_639 | PASS | E1-E8 pass |  |  |
| case_640 | PASS | E1-E8 pass |  |  |
| case_641 | PASS | E1-E8 pass |  |  |
| case_642 | REVIEW | E1-E8 pass | question restricts markets | consistent: The plan funds only the US Eastern market, which is the only eligible market defined in the question. |
| case_643 | REVIEW | E1-E8 pass | question restricts markets | concern: The plan fails to provide the required routing audit for the Spanish delivery as requested by the question. |
