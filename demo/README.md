# Results viewer (static demo)

**Live:** [https://campaigns-results-viewer.vercel.app](https://campaigns-results-viewer.vercel.app)

A static page (plain HTML, CSS and JS) for browsing the planner's saved results: pick one of
the 500 cases, see what was funded and why the other options were not, and see which
evidence was rejected (after the cutoff, superseded, provisional or planning). The worked
sample case_01 is the guided example. A v1-against-v2 view shows the changes on branch `v2`.

Hackathon project, synthetic data, results viewer, not a live agent. There is no backend
and no key, and nothing calls a model. The page's Content-Security-Policy (`vercel.json`)
allows connections only to the site itself.

## Build the data

`data.json` is generated, not typed by hand, and it is not committed. It needs a local run
of the solution (which needs `dataset/` from the official starter repo):

```bash
OUT=output_v2.csv ORCHESTRATE_GEMINI_KEY=unused-cache-only LLM_CACHE_ONLY=1 WRITER_CACHE_ONLY=1 \
  LLM_RUN_ID=demo bash code/run_final.sh                     # or use existing output.csv / traces
python code/main.py --requests dataset/sample_marketing_requests.csv --out submission-stage/sample_plan.csv
python code/tracing/case_traces.py submission-stage/sample_plan.csv \
  --requests dataset/sample_marketing_requests.csv --out-dir code/traces/samples   # case_01 trace
python demo/build_data.py
```

It reads `code/traces/cases/`, `code/traces/samples/case_01.json`, `output.csv` (v1),
`output_v2.csv` (v2), `code/evaluation/evaluation.md` and `V2_CHANGES.md`. It keeps only the
first 200 characters of each question. Parsed quotes, full questions, the rationale column
(it can repeat phrases from later in a question), dataset files and media are left out.

## Preview locally

```bash
cd demo && python -m http.server 8000      # then open http://localhost:8000
```

## Deploy to Vercel (static, from this folder)

```bash
cd demo
npx vercel login                 # once
npx vercel deploy                # preview URL
npx vercel deploy --prod         # production URL
```

`vercel.json` sets no build step and serves this folder as it is. `.vercelignore` leaves out
`build_data.py`. Because `.vercelignore` exists, the CLI uploads the locally built
`data.json` even though git ignores it. After deploying, check that `<url>/data.json` loads.
