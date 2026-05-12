# Quality + Security Baselines (Agent)

> Standard: [`docs/standards/code-quality-and-security-tools.md`](../../../docs/standards/code-quality-and-security-tools.md)

## Files

| File | Tool | Coverage | Refresh |
|---|---|---|---|
| `bandit.json` | bandit (Python SAST) | `agent/**` LOC | every R cycle (~2 weeks) |
| `pip-audit.json` | pip-audit (CVE scan) | uv.lock-resolved deps | every R cycle |
| `llm-guard-summary.json` | llm-guard scanners (R11) | LLM I/O paths | per release |

## R10-L baseline snapshot (2026-04-21)

| Metric | Value | Notes |
|---|---|---|
| bandit total issues | 0 | clean across 2125 LOC |
| bandit HIGH | 0 | gate target: 0 (R11 hard) |
| bandit MEDIUM | 0 | gate target: ≤ baseline |
| pip-audit deps scanned | 106 | uv.lock |
| pip-audit vulns | 0 | clean |

## How to refresh

```bash
docker exec my-ubuntu-dev bash -lc '
  cd /workspace/repos/neobanker-agent
  uv run bandit -r agent -f json -o tests/baselines/quality/bandit.json --severity-level low
  uv run pip-audit --format=json --output=tests/baselines/quality/pip-audit.json
'
```

## How to compare a PR diff

```bash
git show HEAD~1:tests/baselines/quality/bandit.json | jq ".metrics._totals" > /tmp/before.json
jq ".metrics._totals" tests/baselines/quality/bandit.json > /tmp/after.json
diff /tmp/before.json /tmp/after.json
```

## Gate thresholds

See [`docs/standards/code-quality-and-security-tools.md` §3.1](../../../docs/standards/code-quality-and-security-tools.md).
