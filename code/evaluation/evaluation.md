# Evaluation

Run: `output.csv`, 500 of 500 scored cases. Deterministic checks E1-E8 recompute budget, eligibility, scope caps, ad limits, secondary limit, primary evidence and the date cutoff from the raw dataset (see code/evaluation/main.py). FLAG marks questions that restrict markets or define their own booking options; the LLM judge reviews those first.

Summary: PASS 344, REVIEW 156, FAIL 0. Flagged: 156. LLM judge verdicts: 0.

| case_id | verdict | deterministic checks | flags | judge |
|---|---|---|---|---|
| case_36 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_37 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_38 | PASS | E1-E8 pass |  |  |
| case_41 | PASS | E1-E8 pass |  |  |
| case_43 | PASS | E1-E8 pass |  |  |
| case_44 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_46 | PASS | E1-E8 pass |  |  |
| case_47 | PASS | E1-E8 pass |  |  |
| case_48 | PASS | E1-E8 pass |  |  |
| case_49 | PASS | E1-E8 pass |  |  |
| case_50 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_52 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_54 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_55 | PASS | E1-E8 pass |  |  |
| case_57 | PASS | E1-E8 pass |  |  |
| case_58 | PASS | E1-E8 pass |  |  |
| case_59 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_60 | PASS | E1-E8 pass |  |  |
| case_61 | PASS | E1-E8 pass |  |  |
| case_62 | PASS | E1-E8 pass |  |  |
| case_63 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_64 | PASS | E1-E8 pass |  |  |
| case_65 | PASS | E1-E8 pass |  |  |
| case_67 | PASS | E1-E8 pass |  |  |
| case_68 | PASS | E1-E8 pass |  |  |
| case_70 | PASS | E1-E8 pass |  |  |
| case_71 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_72 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_73 | PASS | E1-E8 pass |  |  |
| case_74 | PASS | E1-E8 pass |  |  |
| case_75 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_76 | PASS | E1-E8 pass |  |  |
| case_77 | PASS | E1-E8 pass |  |  |
| case_78 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_80 | PASS | E1-E8 pass |  |  |
| case_81 | PASS | E1-E8 pass |  |  |
| case_82 | PASS | E1-E8 pass |  |  |
| case_83 | PASS | E1-E8 pass |  |  |
| case_85 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_86 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_87 | PASS | E1-E8 pass |  |  |
| case_88 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_89 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_90 | PASS | E1-E8 pass |  |  |
| case_91 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_93 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_94 | PASS | E1-E8 pass |  |  |
| case_99 | PASS | E1-E8 pass |  |  |
| case_100 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_101 | PASS | E1-E8 pass |  |  |
| case_102 | PASS | E1-E8 pass |  |  |
| case_103 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_106 | PASS | E1-E8 pass |  |  |
| case_107 | PASS | E1-E8 pass |  |  |
| case_109 | PASS | E1-E8 pass |  |  |
| case_111 | PASS | E1-E8 pass |  |  |
| case_112 | PASS | E1-E8 pass |  |  |
| case_113 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_114 | PASS | E1-E8 pass |  |  |
| case_115 | PASS | E1-E8 pass |  |  |
| case_116 | PASS | E1-E8 pass |  |  |
| case_117 | PASS | E1-E8 pass |  |  |
| case_118 | PASS | E1-E8 pass |  |  |
| case_119 | PASS | E1-E8 pass |  |  |
| case_121 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_122 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_123 | PASS | E1-E8 pass |  |  |
| case_124 | PASS | E1-E8 pass |  |  |
| case_126 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_127 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_128 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_129 | PASS | E1-E8 pass |  |  |
| case_131 | PASS | E1-E8 pass |  |  |
| case_132 | PASS | E1-E8 pass |  |  |
| case_133 | PASS | E1-E8 pass |  |  |
| case_134 | PASS | E1-E8 pass |  |  |
| case_135 | PASS | E1-E8 pass |  |  |
| case_138 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_139 | PASS | E1-E8 pass |  |  |
| case_140 | PASS | E1-E8 pass |  |  |
| case_141 | PASS | E1-E8 pass |  |  |
| case_142 | PASS | E1-E8 pass |  |  |
| case_143 | PASS | E1-E8 pass |  |  |
| case_145 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_147 | PASS | E1-E8 pass |  |  |
| case_148 | PASS | E1-E8 pass |  |  |
| case_149 | PASS | E1-E8 pass |  |  |
| case_150 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_151 | PASS | E1-E8 pass |  |  |
| case_152 | PASS | E1-E8 pass |  |  |
| case_153 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_155 | PASS | E1-E8 pass |  |  |
| case_156 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_157 | PASS | E1-E8 pass |  |  |
| case_158 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_160 | PASS | E1-E8 pass |  |  |
| case_161 | PASS | E1-E8 pass |  |  |
| case_162 | REVIEW | E1-E8 pass | question restricts markets |  |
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
| case_176 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_177 | PASS | E1-E8 pass |  |  |
| case_178 | PASS | E1-E8 pass |  |  |
| case_179 | PASS | E1-E8 pass |  |  |
| case_180 | PASS | E1-E8 pass |  |  |
| case_182 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_183 | PASS | E1-E8 pass |  |  |
| case_184 | PASS | E1-E8 pass |  |  |
| case_188 | PASS | E1-E8 pass |  |  |
| case_189 | PASS | E1-E8 pass |  |  |
| case_190 | PASS | E1-E8 pass |  |  |
| case_191 | PASS | E1-E8 pass |  |  |
| case_192 | PASS | E1-E8 pass |  |  |
| case_193 | PASS | E1-E8 pass |  |  |
| case_195 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_196 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_197 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_198 | PASS | E1-E8 pass |  |  |
| case_199 | PASS | E1-E8 pass |  |  |
| case_200 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_201 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_202 | PASS | E1-E8 pass |  |  |
| case_205 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_207 | PASS | E1-E8 pass |  |  |
| case_208 | PASS | E1-E8 pass |  |  |
| case_209 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_210 | PASS | E1-E8 pass |  |  |
| case_211 | PASS | E1-E8 pass |  |  |
| case_212 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_213 | PASS | E1-E8 pass |  |  |
| case_214 | PASS | E1-E8 pass |  |  |
| case_215 | PASS | E1-E8 pass |  |  |
| case_216 | PASS | E1-E8 pass |  |  |
| case_217 | PASS | E1-E8 pass |  |  |
| case_218 | PASS | E1-E8 pass |  |  |
| case_219 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_221 | PASS | E1-E8 pass |  |  |
| case_222 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_224 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_225 | PASS | E1-E8 pass |  |  |
| case_226 | PASS | E1-E8 pass |  |  |
| case_227 | PASS | E1-E8 pass |  |  |
| case_228 | PASS | E1-E8 pass |  |  |
| case_229 | PASS | E1-E8 pass |  |  |
| case_231 | PASS | E1-E8 pass |  |  |
| case_232 | PASS | E1-E8 pass |  |  |
| case_233 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_234 | PASS | E1-E8 pass |  |  |
| case_235 | PASS | E1-E8 pass |  |  |
| case_236 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_237 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_238 | PASS | E1-E8 pass |  |  |
| case_240 | PASS | E1-E8 pass |  |  |
| case_241 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_242 | PASS | E1-E8 pass |  |  |
| case_243 | PASS | E1-E8 pass |  |  |
| case_244 | PASS | E1-E8 pass |  |  |
| case_245 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_246 | PASS | E1-E8 pass |  |  |
| case_247 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_249 | PASS | E1-E8 pass |  |  |
| case_250 | PASS | E1-E8 pass |  |  |
| case_251 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_253 | PASS | E1-E8 pass |  |  |
| case_254 | PASS | E1-E8 pass |  |  |
| case_255 | PASS | E1-E8 pass |  |  |
| case_256 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_257 | PASS | E1-E8 pass |  |  |
| case_258 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_260 | PASS | E1-E8 pass |  |  |
| case_261 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_263 | PASS | E1-E8 pass |  |  |
| case_264 | PASS | E1-E8 pass |  |  |
| case_265 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_266 | REVIEW | E1-E8 pass | question restricts markets |  |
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
| case_282 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_283 | PASS | E1-E8 pass |  |  |
| case_285 | PASS | E1-E8 pass |  |  |
| case_287 | PASS | E1-E8 pass |  |  |
| case_288 | PASS | E1-E8 pass |  |  |
| case_289 | PASS | E1-E8 pass |  |  |
| case_290 | PASS | E1-E8 pass |  |  |
| case_291 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_293 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_294 | PASS | E1-E8 pass |  |  |
| case_295 | PASS | E1-E8 pass |  |  |
| case_296 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_297 | PASS | E1-E8 pass |  |  |
| case_298 | PASS | E1-E8 pass |  |  |
| case_299 | PASS | E1-E8 pass |  |  |
| case_300 | PASS | E1-E8 pass |  |  |
| case_302 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_303 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_304 | PASS | E1-E8 pass |  |  |
| case_305 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_306 | PASS | E1-E8 pass |  |  |
| case_307 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_308 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_309 | PASS | E1-E8 pass |  |  |
| case_311 | PASS | E1-E8 pass |  |  |
| case_312 | PASS | E1-E8 pass |  |  |
| case_313 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_314 | PASS | E1-E8 pass |  |  |
| case_315 | PASS | E1-E8 pass |  |  |
| case_316 | PASS | E1-E8 pass |  |  |
| case_317 | PASS | E1-E8 pass |  |  |
| case_318 | PASS | E1-E8 pass |  |  |
| case_319 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_320 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_322 | PASS | E1-E8 pass |  |  |
| case_323 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_325 | PASS | E1-E8 pass |  |  |
| case_326 | PASS | E1-E8 pass |  |  |
| case_327 | PASS | E1-E8 pass |  |  |
| case_328 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_329 | PASS | E1-E8 pass |  |  |
| case_330 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_331 | PASS | E1-E8 pass |  |  |
| case_332 | PASS | E1-E8 pass |  |  |
| case_333 | PASS | E1-E8 pass |  |  |
| case_334 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_335 | PASS | E1-E8 pass |  |  |
| case_336 | PASS | E1-E8 pass |  |  |
| case_337 | PASS | E1-E8 pass |  |  |
| case_339 | PASS | E1-E8 pass |  |  |
| case_340 | PASS | E1-E8 pass |  |  |
| case_342 | PASS | E1-E8 pass |  |  |
| case_343 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_346 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_347 | PASS | E1-E8 pass |  |  |
| case_348 | PASS | E1-E8 pass |  |  |
| case_349 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_350 | PASS | E1-E8 pass |  |  |
| case_351 | PASS | E1-E8 pass |  |  |
| case_352 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_353 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_354 | PASS | E1-E8 pass |  |  |
| case_355 | PASS | E1-E8 pass |  |  |
| case_358 | PASS | E1-E8 pass |  |  |
| case_359 | PASS | E1-E8 pass |  |  |
| case_360 | PASS | E1-E8 pass |  |  |
| case_361 | PASS | E1-E8 pass |  |  |
| case_362 | PASS | E1-E8 pass |  |  |
| case_364 | PASS | E1-E8 pass |  |  |
| case_365 | PASS | E1-E8 pass |  |  |
| case_366 | PASS | E1-E8 pass |  |  |
| case_367 | PASS | E1-E8 pass |  |  |
| case_370 | PASS | E1-E8 pass |  |  |
| case_371 | PASS | E1-E8 pass |  |  |
| case_372 | PASS | E1-E8 pass |  |  |
| case_374 | PASS | E1-E8 pass |  |  |
| case_375 | PASS | E1-E8 pass |  |  |
| case_376 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_377 | PASS | E1-E8 pass |  |  |
| case_378 | PASS | E1-E8 pass |  |  |
| case_379 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_380 | PASS | E1-E8 pass |  |  |
| case_382 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_383 | PASS | E1-E8 pass |  |  |
| case_384 | PASS | E1-E8 pass |  |  |
| case_385 | PASS | E1-E8 pass |  |  |
| case_386 | PASS | E1-E8 pass |  |  |
| case_387 | PASS | E1-E8 pass |  |  |
| case_388 | PASS | E1-E8 pass |  |  |
| case_389 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_390 | PASS | E1-E8 pass |  |  |
| case_391 | PASS | E1-E8 pass |  |  |
| case_392 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_393 | PASS | E1-E8 pass |  |  |
| case_394 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_395 | PASS | E1-E8 pass |  |  |
| case_396 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_397 | PASS | E1-E8 pass |  |  |
| case_398 | PASS | E1-E8 pass |  |  |
| case_399 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_400 | PASS | E1-E8 pass |  |  |
| case_401 | PASS | E1-E8 pass |  |  |
| case_402 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_404 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_406 | PASS | E1-E8 pass |  |  |
| case_407 | PASS | E1-E8 pass |  |  |
| case_408 | PASS | E1-E8 pass |  |  |
| case_409 | PASS | E1-E8 pass |  |  |
| case_411 | PASS | E1-E8 pass |  |  |
| case_412 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_413 | PASS | E1-E8 pass |  |  |
| case_414 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_415 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_416 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_417 | PASS | E1-E8 pass |  |  |
| case_418 | PASS | E1-E8 pass |  |  |
| case_419 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_421 | PASS | E1-E8 pass |  |  |
| case_422 | PASS | E1-E8 pass |  |  |
| case_423 | PASS | E1-E8 pass |  |  |
| case_424 | PASS | E1-E8 pass |  |  |
| case_425 | PASS | E1-E8 pass |  |  |
| case_426 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_427 | PASS | E1-E8 pass |  |  |
| case_429 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_430 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_431 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_432 | PASS | E1-E8 pass |  |  |
| case_433 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_434 | PASS | E1-E8 pass |  |  |
| case_435 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_436 | PASS | E1-E8 pass |  |  |
| case_437 | PASS | E1-E8 pass |  |  |
| case_438 | PASS | E1-E8 pass |  |  |
| case_440 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_441 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_442 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_443 | PASS | E1-E8 pass |  |  |
| case_444 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_446 | REVIEW | E1-E8 pass | question restricts markets |  |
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
| case_457 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_458 | PASS | E1-E8 pass |  |  |
| case_459 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_460 | PASS | E1-E8 pass |  |  |
| case_461 | PASS | E1-E8 pass |  |  |
| case_462 | PASS | E1-E8 pass |  |  |
| case_463 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_464 | PASS | E1-E8 pass |  |  |
| case_465 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_466 | PASS | E1-E8 pass |  |  |
| case_467 | PASS | E1-E8 pass |  |  |
| case_468 | PASS | E1-E8 pass |  |  |
| case_469 | PASS | E1-E8 pass |  |  |
| case_470 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_471 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_472 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_473 | PASS | E1-E8 pass |  |  |
| case_474 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_477 | REVIEW | E1-E8 pass | question restricts markets, question defines booking options |  |
| case_479 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_480 | PASS | E1-E8 pass |  |  |
| case_481 | PASS | E1-E8 pass |  |  |
| case_482 | PASS | E1-E8 pass |  |  |
| case_483 | PASS | E1-E8 pass |  |  |
| case_484 | PASS | E1-E8 pass |  |  |
| case_485 | PASS | E1-E8 pass |  |  |
| case_486 | PASS | E1-E8 pass |  |  |
| case_487 | PASS | E1-E8 pass |  |  |
| case_488 | PASS | E1-E8 pass |  |  |
| case_490 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_491 | PASS | E1-E8 pass |  |  |
| case_492 | PASS | E1-E8 pass |  |  |
| case_494 | PASS | E1-E8 pass |  |  |
| case_495 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_497 | PASS | E1-E8 pass |  |  |
| case_498 | PASS | E1-E8 pass |  |  |
| case_499 | PASS | E1-E8 pass |  |  |
| case_500 | PASS | E1-E8 pass |  |  |
| case_501 | PASS | E1-E8 pass |  |  |
| case_502 | PASS | E1-E8 pass |  |  |
| case_503 | PASS | E1-E8 pass |  |  |
| case_505 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_507 | PASS | E1-E8 pass |  |  |
| case_510 | PASS | E1-E8 pass |  |  |
| case_512 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_513 | PASS | E1-E8 pass |  |  |
| case_514 | PASS | E1-E8 pass |  |  |
| case_515 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_516 | PASS | E1-E8 pass |  |  |
| case_517 | PASS | E1-E8 pass |  |  |
| case_518 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_519 | PASS | E1-E8 pass |  |  |
| case_520 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_521 | PASS | E1-E8 pass |  |  |
| case_522 | PASS | E1-E8 pass |  |  |
| case_523 | PASS | E1-E8 pass |  |  |
| case_525 | PASS | E1-E8 pass |  |  |
| case_526 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_528 | PASS | E1-E8 pass |  |  |
| case_529 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_531 | PASS | E1-E8 pass |  |  |
| case_532 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_533 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_534 | PASS | E1-E8 pass |  |  |
| case_535 | PASS | E1-E8 pass |  |  |
| case_536 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_537 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_538 | PASS | E1-E8 pass |  |  |
| case_539 | PASS | E1-E8 pass |  |  |
| case_541 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_542 | PASS | E1-E8 pass |  |  |
| case_543 | PASS | E1-E8 pass |  |  |
| case_544 | PASS | E1-E8 pass |  |  |
| case_545 | PASS | E1-E8 pass |  |  |
| case_546 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_547 | PASS | E1-E8 pass |  |  |
| case_548 | PASS | E1-E8 pass |  |  |
| case_550 | PASS | E1-E8 pass |  |  |
| case_551 | PASS | E1-E8 pass |  |  |
| case_552 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_553 | PASS | E1-E8 pass |  |  |
| case_554 | PASS | E1-E8 pass |  |  |
| case_555 | PASS | E1-E8 pass |  |  |
| case_556 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_557 | PASS | E1-E8 pass |  |  |
| case_559 | PASS | E1-E8 pass |  |  |
| case_561 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_562 | PASS | E1-E8 pass |  |  |
| case_565 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_567 | PASS | E1-E8 pass |  |  |
| case_568 | PASS | E1-E8 pass |  |  |
| case_569 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_570 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_571 | PASS | E1-E8 pass |  |  |
| case_572 | PASS | E1-E8 pass |  |  |
| case_573 | PASS | E1-E8 pass |  |  |
| case_574 | PASS | E1-E8 pass |  |  |
| case_575 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_576 | PASS | E1-E8 pass |  |  |
| case_577 | PASS | E1-E8 pass |  |  |
| case_578 | PASS | E1-E8 pass |  |  |
| case_579 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_580 | PASS | E1-E8 pass |  |  |
| case_581 | PASS | E1-E8 pass |  |  |
| case_582 | PASS | E1-E8 pass |  |  |
| case_584 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_585 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_586 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_587 | PASS | E1-E8 pass |  |  |
| case_588 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_589 | PASS | E1-E8 pass |  |  |
| case_590 | PASS | E1-E8 pass |  |  |
| case_591 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_592 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_593 | PASS | E1-E8 pass |  |  |
| case_595 | PASS | E1-E8 pass |  |  |
| case_596 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_597 | PASS | E1-E8 pass |  |  |
| case_598 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_599 | PASS | E1-E8 pass |  |  |
| case_600 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_601 | PASS | E1-E8 pass |  |  |
| case_602 | PASS | E1-E8 pass |  |  |
| case_603 | PASS | E1-E8 pass |  |  |
| case_604 | PASS | E1-E8 pass |  |  |
| case_605 | REVIEW | E1-E8 pass | question restricts markets |  |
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
| case_618 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_619 | PASS | E1-E8 pass |  |  |
| case_620 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_621 | PASS | E1-E8 pass |  |  |
| case_622 | PASS | E1-E8 pass |  |  |
| case_624 | PASS | E1-E8 pass |  |  |
| case_625 | PASS | E1-E8 pass |  |  |
| case_626 | REVIEW | E1-E8 pass | question defines booking options |  |
| case_627 | PASS | E1-E8 pass |  |  |
| case_628 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_629 | PASS | E1-E8 pass |  |  |
| case_631 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_632 | PASS | E1-E8 pass |  |  |
| case_634 | PASS | E1-E8 pass |  |  |
| case_635 | PASS | E1-E8 pass |  |  |
| case_638 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_639 | PASS | E1-E8 pass |  |  |
| case_640 | PASS | E1-E8 pass |  |  |
| case_641 | PASS | E1-E8 pass |  |  |
| case_642 | REVIEW | E1-E8 pass | question restricts markets |  |
| case_643 | REVIEW | E1-E8 pass | question restricts markets |  |
