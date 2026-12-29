# AI keys and Gemini comparison

Date: 2026-12-29. Research only. No production code, frozen rule or existing
report was edited. Scripts and raw output are under `scratch/src_ai/`.

## 1. AI key inventory (names only; values never read into output)

Names visible in the shell environment:

- **AI key:** `GEMINI_API_KEY` only.
- **Market/search data keys (not AI):** `ALPHAVANTAGE_API_KEY`,
  `BUSINESSQUANT_API_KEY`, `EODHD_API_TOKEN`, `FMP_API_KEY`, `KAGGLE_KEY`,
  `MASSIVE_API_KEY`, `TAVILY_API_KEY`, `TIINGO_API_KEY`,
  `TWELVEDATA_API_KEY`, `WISESHEETS_API_KEY`.

No OpenAI, Anthropic, Groq, Mistral, DeepSeek, OpenRouter, Perplexity, xAI or
Cohere key name is present. `.streamlit/` contains only `config.toml`; no
Streamlit secrets file is present in this sandbox.

If the user has other AI keys, they must be saved in Freebuff under
**Settings -> Project settings -> Secrets**. Useful names if wanted:
`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`. GitHub Actions uses
repository secrets, so any key needed by the two-week workflow must also be
saved under **Settings -> Secrets and variables -> Actions -> New repository
secret** with the same name. Do not paste keys in chat or files.

## 2. Live Gemini test

Test script: `scratch/src_ai/test_gemini.py`. Key was read from the environment
only, sent in the `x-goog-api-key` header, and never printed or saved.

| Call | Model | Result | Latency |
|---|---|---|---:|
| Tiny prompt (`Reply with exactly: OK`) | `gemini-3.1-flash-lite` | HTTP 503, no text | 13.42 s |
| Tiny prompt | `gemini-flash-lite-latest` | HTTP 200, `OK` | 1.22 s |
| Research comparison prompt (8,448 chars) | `gemini-flash-lite-latest` | HTTP 200, 4,271-char answer | 4.60 s |

Total: 3 HTTP calls. Observed failure mode: the first default model returned
503; the existing fallback list in `tools/gemini_brief.py` worked. No 429/quota
error was seen in this tiny test. Long-run quota and cost limits were not
tested. `tools/gemini_brief.py --check` passes offline.

## 3. Gemini opinion (verbatim AI text, not fact)

The prompt gave Gemini a compact summary of `worker_final_summary.md`,
`worker_audit.md`, and `recommended_formula.md`. No
`reports/source_expansion/*.md` files existed when the call ran. The response
is saved at `scratch/src_ai/gemini_compare.txt` and is reproduced here as **AI
opinion**, not verified evidence.

```text
Based on the independent research context provided, here is a concise structured answer:

### (a) The 5 biggest gaps before changing the safe-buy price rule
1. **Lack of true long-term history:** No true 20-year stock-by-stock price and fundamental history exists (useful broad samples only cover 2010–2025).
2. **Missing point-in-time data fields:** Essential historical data fields—such as point-in-time fair values, safe buys, analyst targets, and historical 52-week highs—do not exist in the saved history.
3. **Universally unproven rules:** Out of dozens of candidate tests and composite panels, 0 strict passes were found (with only 1 fragile small-cap pass in 81 tests that failed in mid/large caps).
4. **Fragile cross-universe behavior:** Quality and filter criteria that help small/mid caps routinely hurt large caps or exacerbate worst-year losses.
5. **Weak predictive power from big investors:** 13F and manager trade data showed no statistically reliable skill (buy-minus-sell spread around -0.4%, manager mean -1.04%), meaning external institutional footprints cannot currently anchor a safe-buy rule.

---

### (b) Rank of data sources/fields most likely to improve a safe-buy price
1. **Point-in-Time 52-Week Highs & Historical Closes:** *Why:* Crucial for implementing the only supported practical adjustment—the near-high veto (requiring prices to sit safely below recent peaks to avoid "Best Buy" traps).
2. **Point-in-Time Analyst Targets & Valuation Ceilings:** *Why:* Essential to prevent formulas from inflating safe-buy prices based on stale or overly optimistic forward-looking targets.
3. **Point-in-Time Fundamental Quality Metrics (Balance Sheet / Earnings Yield):** *Why:* Helps separate value traps from legitimate buy opportunities, provided they are calibrated differently across market caps.
4. **Insider Cluster and Short-Interest Dynamics:** *Why:* Offers snapshot and exploratory sentiment context (e.g., avoiding high days-to-cover), though currently secondary to price ceilings.
5. **13F Institutional Trade Filings:** *Why:* Ranked lowest because historical backtests indicate aggregate manager moves lack predictive alpha and introduce a 45-day reporting lag.

---

### (c) Unconventional analysis methods or signals worth testing next, with cautions
* **Deep-Drawdown Recovery Timelines:** Testing how fast stocks recover from specific drawdown thresholds. *Caution:* Currently a candidate filter rather than a proven standalone rule; prone to in-sample overfitting.
* **Short-Interest Exhaustion (Days-to-Cover extremes):** Testing top-fifth DTC ratios as explicit "avoid" signals. *Caution:* Failed to survive multiple-testing corrections historically.
* **Institutional Flow Divergence:** Tracking anomalies where insider clusters contradict institutional 13F sales. *Caution:* Highly noisy due to 13F reporting lags and lack of cost-basis visibility.

---

### (d) Practical biweekly data pipeline & operational cautions
* **Pipeline Workflow (Biweekly / Every 14 Days):**
  1. *Fetch Market & Price Data:* Pull latest adjusted closes and 52-week highs via paid price APIs.
  2. *Fetch Fundamentals & Estimates:* Ingest updated quarterly accounting data and analyst consensus targets.
  3. *Fetch Institutional/Alternative Data:* Pull fresh 13F filings (when available) and search/news sentiment data.
  4. *Run Validation Harness:* Execute evaluation scripts (`tools/safe_buy_eval.py`) to test overlay metrics against historical baselines without modifying frozen production scores.
  5. *Apply Conservative Overlays:* Generate non-scoring confidence labels (e.g., strict limit using `min(frozen safe, 85% of 52W high, analyst cap)`).
* **Cautions:**
  * **Cost & Rate Limits:** Paid APIs for high-frequency pricing, deep fundamentals, and AI search can scale expenses rapidly; strict batching and caching are required.
  * **Legal & Compliance:** Respect Terms of Service for scraping web/search data; ensure 13F and financial data usage complies with vendor redistribution and commercial limits.
  * **Reliability:** Never allow automated pipeline outputs to directly overwrite frozen production scores or buy-zone rules without explicit human audit; maintain strict separation between research views and production logic.
```

## 4. Agreement with the worker evidence

- **Agrees on gaps:** missing point-in-time fair value/safe-buy/analyst paths,
  no full 20-year history, 0 strict passes, cross-universe fragility, and weak
  13F skill. These match `worker_audit.md` and `worker_robustness.md`.
- **Agrees on source ranking:** historical 52-week highs/closes first, then
  point-in-time analyst targets, then point-in-time fundamentals, then
  insider/short interest, with 13F lowest. This matches the workers' finding
  that the near-high veto is the clearest practical guard and that 13F data is
  lagged and not proven.
- **Agrees on unconventional ideas:** drawdown recovery, days-to-cover and
  insider/13F divergence are already exploratory in the worker reports; Gemini
  correctly warns about overfitting and lag.
- **Disagrees/limits:** Gemini calls the near-high veto "the only supported
  practical adjustment" but it is still not statistically proven; the workers
  found only exploratory evidence. Gemini's pipeline is generic and does not
  rank the actual saved keys or mention specific source licences. Its output
  is useful as a checklist, not as new evidence. It did not see the new
  `reports/source_expansion/` reports because they did not exist yet.

## 5. Safe use of Gemini in the app and biweekly refresh

Current helper `tools/gemini_brief.py` already has: 24-hour cache keyed by
ticker+URL; URL allowlist to `https://www.sec.gov/Archives/edgar/data/`;
prompt-injection instructions; failure fallback across four models; key in a
header only; output labelled in the app as "AI filing brief / AI summary" and
not used in any score; cache directory ignored by git. `--check` passes.

Recommended changes (not applied here; parent agent owns production edits):

1. **Make the working model first or retry 503:** `gemini-3.1-flash-lite`
   returned 503 while `gemini-flash-lite-latest` answered. Keep fallback, add a
   small retry/backoff or put `gemini-flash-lite-latest` first after a live
   probe. Add an optional `GEMINI_MODEL` override.
2. **Add a daily call cap and usage counter** for the workflow (for example
   50-100 calls per run), cache negative results briefly, and never retry a
   failed call in a tight loop.
3. **Use Gemini only for bounded, labelled text tasks in the biweekly run:**
   latest SEC filing briefs changed since the last run, and optional summaries
   of new news/source files. Send a compact source-text-only prompt and label
   output as AI opinion. Do not let it write scores, ranks, safe-buy prices, or
   alerts.
4. **Keep one provider adapter:** only Gemini is configured today. If another
   AI key is saved later, add a separate adapter with the same cache, label,
   rate cap and no-key-log rules rather than mixing keys in one function.
5. **For source comparison jobs:** hash the input text for caching, cap input
   at 10-15k characters, and store the result under `reports/` or a cache
   folder with the model name and timestamp.
6. **Security:** keep the SEC URL allowlist for filing fetches. If Tavily or
   other web text is ever sent to Gemini, treat it as untrusted text, strip
   instructions, and never include API keys or private settings in prompts.

## 6. Files written

- `scratch/src_ai/test_gemini.py` — tiny key/model test and comparison prompt.
- `scratch/src_ai/gemini_compare.json` — metadata and full response (no key).
- `scratch/src_ai/gemini_compare.txt` — full Gemini response text.
- `reports/source_expansion/ai_keys.md` — this report.

No production file was changed and nothing was committed.
