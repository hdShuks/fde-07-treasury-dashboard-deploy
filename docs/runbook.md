# Runbook: Larkspur Treasury Dashboard

Audience: the client's platform team taking over the service after the engagement.

## Service at a glance

| Item | Value |
|---|---|
| Components | nginx frontend (port 8080), FastAPI backend (port 8000), PostgreSQL 16 |
| Health | `GET /healthz` (nginx), `GET /health/live` and `GET /health/ready` (API; ready checks the database) |
| Metrics | `GET /metrics` on the API (request count, error count, latency sum) |
| Logs | JSON lines on stdout, one per request, with `request_id` (also returned as `x-request-id`) |
| Config | Environment variables only. See `backend/app/config.py`. No secrets in the image. |

## Release flow

1. Pull request: lint, unit tests on SQLite and Postgres, Terraform fmt and validate, full Docker Compose stack built and smoke-tested through nginx.
2. Merge to `main`: the same checks; images are pushed to GHCR, tagged with the commit SHA, only if the repo variable `PUBLISH_IMAGES=true`.
3. Deploy: run the `deploy` workflow by hand with the SHA. It plans by default; `apply` needs a reviewer on the GitHub environment. ECS rolls out with the deployment circuit breaker, which rolls back automatically if new tasks fail health checks.

## Rollback

Run `deploy` again with the previous good SHA and `apply` checked. Images are immutable per SHA, so this restores the exact previous build. The database schema is created additively, so an older app version can run against it.

## Common alerts

| Symptom | First checks |
|---|---|
| `/health/ready` returns 503 | Database reachable? Security group from app to DB on 5432? Secret rotation changed the password? |
| UI shows "Could not load data" | nginx `BACKEND_URL` correct for the environment? Backend container healthy? |
| Liquidity "breach" alert | Business alert, not a system fault: route to the treasury desk per policy. Thresholds are `MIN_LIQUIDITY_DAYS`, `MIN_RESERVE_RATIO`, `MAX_ATTESTATION_AGE_DAYS`. |

## Security notes

- Containers run as non-root; the frontend uses the unprivileged nginx image with a strict Content-Security-Policy.
- The RDS master password is generated and stored by AWS Secrets Manager and injected into the task at start; it never appears in Terraform code, state outputs or the image.
- The load balancer only accepts traffic from `allowed_cidrs` (empty by default). Add TLS with an ACM certificate before any real use.
- CI uses short-lived credentials: `GITHUB_TOKEN` for GHCR and GitHub OIDC for AWS. No long-lived cloud keys are stored in the repo.
