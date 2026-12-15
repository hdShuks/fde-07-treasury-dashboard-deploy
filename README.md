# Treasury and Stablecoin Liquidity Dashboard: Production Deployment

A full-stack app shipped the way a client's platform team would expect: containerised, tested in CI against a real database, smoke-tested as a whole stack, published as versioned images, and deployable to AWS with Terraform behind a manual, reviewed release step.

Part of an FDE portfolio built around a fictional client, **Larkspur Bank**. All data is synthetic, and no cloud resources are created by this repo unless someone deliberately runs the deploy workflow with their own AWS account.

## The problem

Larkspur's treasury desk checks cash across correspondent (nostro) accounts in six currencies, plus the reserves behind its USD stablecoin pilot (USDL), using spreadsheets refreshed by hand. They want one screen that answers:

- How much cash do we hold, by account and currency, in USD terms?
- How many days of net outflows can each currency cover, and which are under policy?
- Is USDL fully backed, what is the reserve mix, and is the attestation current?

## What's in the app

- **Backend** (FastAPI, SQLAlchemy, Postgres): positions, liquidity runway per currency from forecast flows, stablecoin reserve ratio history, and policy alerts with thresholds set by environment variables.
- **Frontend**: a dependency-free dashboard (HTML, CSS, vanilla JS) served by unprivileged nginx, which also proxies `/api`.
- **Operability**: liveness and readiness probes, JSON request logs with request IDs, a `/metrics` endpoint, container health checks, non-root images.

```mermaid
flowchart LR
  U[Treasury user] --> ALB[Load balancer<br/>allow-listed CIDRs]
  subgraph ECS Fargate task
    N[nginx frontend :8080] -->|/api via localhost| A[FastAPI backend :8000]
  end
  ALB --> N
  A --> DB[(RDS Postgres<br/>encrypted, private subnets)]
  SM[Secrets Manager<br/>DB password] -.injected at start.-> A
  A --> CW[CloudWatch logs]
```

## Delivery pipeline

```mermaid
flowchart LR
  PR[Push or PR] --> T[Lint + tests<br/>SQLite and Postgres service]
  PR --> TF[Terraform fmt + validate]
  T --> S[Build images, docker compose up,<br/>smoke test through nginx]
  S --> P{main and<br/>PUBLISH_IMAGES?}
  TF --> P
  P -->|yes| G[Push to GHCR<br/>tagged by commit SHA]
  G --> D[Manual deploy workflow<br/>plan, reviewer, apply]
  D --> E[ECS rolling deploy<br/>auto-rollback on failed health]
```

| File | What it does |
|---|---|
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | Tests, Terraform checks, full-stack smoke test, optional image publish |
| [.github/workflows/deploy.yml](.github/workflows/deploy.yml) | Manual plan or apply to staging or prod, AWS access by OIDC |
| [docker-compose.yml](docker-compose.yml) | Local stack: Postgres, API, frontend |
| [infra/terraform](infra/terraform) | VPC, ALB, ECS Fargate service, RDS with managed secret, CloudWatch |
| [docs/runbook.md](docs/runbook.md) | Handover runbook: health, release, rollback, alerts, security |

## Run it

```bash
# API only, on SQLite
cd backend && pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload        # http://localhost:8000/docs
python -m pytest -q

# Full stack in Docker
cp .env.example .env                 # set a local POSTGRES_PASSWORD
docker compose up --build            # http://localhost:8080
./scripts/smoke.sh http://localhost:8080
```

## Deploying for real (not done here)

Applying the Terraform creates billable AWS resources (load balancer, Fargate task, RDS instance). To use it: create a GitHub OIDC role in your AWS account and save its ARN as the `AWS_DEPLOY_ROLE_ARN` secret, set `TF_STATE_BUCKET` and `PUBLISH_IMAGES=true` as repo variables, add reviewers to the `staging` and `prod` environments, then run the `deploy` workflow with a published commit SHA. Add an HTTPS listener with an ACM certificate before exposing it.

## Design choices

- **One task, two containers** keeps the frontend-to-API hop on localhost and the security groups simple. The nginx upstream is set per environment through `BACKEND_URL`.
- **Publishing and deploying are opt-in**, so forks and demos never push images or touch a cloud account by accident.
- **Policy thresholds live in config, not code**, because treasury limits change more often than the software.

## Portfolio

1. [Customer discovery: payment reconciliation](https://github.com/hdShuks/fde-01-customer-discovery-payment-reconciliation)
2. [Rapid prototype: trade-document AI extractor](https://github.com/hdShuks/fde-02-trade-doc-ai-extractor)
3. [Enterprise integration: payments hub](https://github.com/hdShuks/fde-03-payments-integration-hub)
4. [Enterprise RAG: compliance assistant](https://github.com/hdShuks/fde-04-compliance-rag-assistant)
5. [Agentic workflow: payment exceptions agent](https://github.com/hdShuks/fde-05-payment-exceptions-agent)
6. [AI evaluations: eval harness](https://github.com/hdShuks/fde-06-ai-eval-harness)
7. Production deployment: this repo
