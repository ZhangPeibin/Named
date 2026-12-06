# Agent Platform Rollout and Rollback

## Scope

This runbook covers the agent platform changes:

- temporal memory
- durable agent jobs
- shared content and context cache
- SSE streaming for Talk, Timeline, Ask, Practice, and Daily
- async Talk audio
- fast-model routing and provider fallback

## Feature flags

| Flag | Default | Effect |
| --- | --- | --- |
| `MEMORY_TIMELINE_ENABLED` | `false` | Extracts and writes temporal learner facts |
| `TALK_ASYNC_AUDIO_ENABLED` | `false` | Returns Talk text before TTS, then synthesizes in the background |
| `AGENT_JOBS_WORKER_ENABLED` | `true` | Runs the durable job worker |
| `AI_FAST_MODEL` | empty | Fast tier override; empty falls back to `AI_MODEL` |
| `AI_FALLBACK_MODEL` | empty | Secondary provider model used by `FallbackModel` |

Streaming endpoints are always enabled. The app no longer has REST fallbacks.

## Deployment steps

1. Deploy the backend. Migrations apply and workers start.
2. Verify `/health/live`, `/health/ready`, `/metrics`, and one streaming endpoint.
3. Enable `MEMORY_TIMELINE_ENABLED=true` separately if memory is in scope.
4. Enable `TALK_ASYNC_AUDIO_ENABLED=true` separately after streaming is stable.
5. Do not enable both memory and async audio in the same step unless the change is small and reversible.

## Metrics

`GET /metrics` exposes:

- `agent_ttft_ms` and `agent_latency_ms`
- `agent_runs_total` and `agent_errors_total`
- `agent_input_tokens_total` and `agent_output_tokens_total`
- `agent_cache_hits_total` and `agent_cache_misses_total`
- `agent_jobs_processed_total` and `agent_job_lag_ms`

Watch for:

- P95 stream latency regression
- error rate by agent
- cache hit rate
- job lag and failed job rate
- provider fallback frequency

## Verification before widening

```bash
cd backend
make test
make lint
make format-check

# Optional, requires provider credentials:
uv run python scripts/eval_agents.py

# Against a running API:
uv run python scripts/load_test.py --url http://127.0.0.1:8000/health/live --requests 200 --concurrency 20
```

For SSE load, point the load test at a streaming endpoint with an authenticated header.

## Rollback

1. Set `TALK_ASYNC_AUDIO_ENABLED=false` to restore inline Talk audio.
2. Set `MEMORY_TIMELINE_ENABLED=false` to stop new fact extraction.
3. If the job worker is causing pressure, set `AGENT_JOBS_WORKER_ENABLED=false`. Rows remain queued and can be drained later.
4. Restart the API container or service.
5. Do not downgrade migrations `0038_temporal_memory`, `0039_agent_jobs`, or `0040_agent_cache` while the new code has written data. Keep the columns and tables; disable writes with flags instead.

## Known limits

- Daily client uses the stream provider. If the stream returns a non-`404` error, Daily does not fall back automatically.
- `MEMORY_TIMELINE_ENABLED` uses the job worker. Disabling the worker leaves memory jobs pending.
- Sentence-level audio currently reuses the cached `/audio/speech` endpoint; it does not yet use a server-side sentence job table.
