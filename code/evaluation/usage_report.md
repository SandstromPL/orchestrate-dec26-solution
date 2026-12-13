# Token usage and cost

Run over 500 requests; usage from `traces/usage_log.jsonl` (one line per model call).

Provider: DeepSeek (OpenAI-compatible API). Prices: https://api-docs.deepseek.com/quick_start/pricing (checked 2026-12-13). Each call is priced at the
peak or off-peak rate of the hour it was made (peak: 01:00-04:00 and 06:00-10:00 UTC, Mon-Fri).

## Final run

| Model | Purpose | Live calls | Cached calls | Input tokens (cache hit / miss) | Output tokens | Est. cost |
|---|---|---|---|---|---|---|
| deepseek-flash | agent 990, agent:inspect_media 18 | 1,008 | 0 | 8,142,406 (6,031,360 / 2,111,046) | 1,691,791 | $1.3498 |

| Total | Value |
|---|---|
| Requests in the run | 500 |
| Input tokens | 8,142,406 |
| Output tokens | 1,691,791 |
| Of which thinking (reasoning) tokens | 1,382,577 |
| Total tokens | 9,834,197 |
| Average tokens per request | 19,668 |
| Estimated total cost | $1.3498 |
| Estimated cost per request | $0.00270 |

## One-time media catalog (reused by every run)

Built once by `code/tools/media_prep.py` with deepseek-flash vision: 88 calls, 136,245 input and 76,666 output tokens, about $0.0623. The final run reads the stored catalog, so these tokens are not repeated.

## Notes

- Cached calls replay a stored response for an identical request and cost nothing; the final run was
  made with fresh calls so the figures above are real spend.
- DeepSeek prices cache-hit input (repeated prompt prefixes within a case) far below cache-miss input.
- Rates used: {"deepseek-flash": {"off_peak": {"hit": 0.003, "miss": 0.15, "out": 0.6}, "peak": {"hit": 0.006, "miss": 0.3, "out": 1.2}}} (USD per 1M tokens).
