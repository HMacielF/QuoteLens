# QuoteLens

![Deploy](https://github.com/HMacielF/QuoteLens/actions/workflows/main_quotelensapp.yml/badge.svg)

QuoteLens is a cloud web app that helps homeowners compare countertop contractor estimates
side by side. Users upload 2 to 5 PDF quotes. The app extracts the contractor, price, square
footage and services, the user reviews and confirms each quote, and the app shows the total
price, price per sq ft, and whether each service is included, extra, excluded or not
mentioned. The comparison uses fixed rules, not AI.

Prototype scope: countertop installation estimates (INST347 Cloud Computing team project).

**Live site:** https://quotelensapp-dubedsh9d3dafzcg.centralus-01.azurewebsites.net

## Team
- Hugo Maciel Fraga: team lead, countertop industry review
- Kristi Sunwar: DevOps and deployment (GitHub Actions)
- Adela Wallis: data ingestion with Document Intelligence
- Crislen Flores: frontend

## Repository layout

| Path | What it is |
|---|---|
| `frontend/` | React web app (Vite). Deployed to the `quotelensapp` Web App |
| `api/` | Python Azure Functions API, tests and scripts. Deployed to `quotelens-api-hmf` |
| `samples/` | Redacted and synthetic sample quotes, plus expected extraction values |
| `infra/main.bicep` | Infrastructure as code. **Stale** until issue #11 is done |
| `docs/` | Handoff, project status, decisions and the ingestion guide |
| `.github/workflows/` | `checks.yml` tests every pull request; `main_quotelensapp.yml` deploys `frontend/` on pushes to `main` |

## Architecture
| Layer | Azure service |
|---|---|
| Compute | Azure Functions (Python 3.12) |
| Database | Cosmos DB (users, comparisons, quotes) |
| Object storage | Blob Storage (original PDFs, owner-only access) |
| UI | React app on App Service (Linux, Node 22) |
| AI | Azure AI model deployment and Document Intelligence that read the PDF |
| Sign-in | Email and password through Firebase Authentication |
| Automation | GitHub Actions (deploy), Bicep (`infra/main.bicep`) |

Flow: upload PDF → Function saves it to Blob Storage → AI extracts the fields → user
reviews and corrects them → confirmed data is saved to Cosmos DB → comparison page.

## Setup

API (Python 3.12 and Azure Functions Core Tools 4):

```bash
cd api
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp local.settings.example.json local.settings.json   # never commit this file
pytest
func start                                           # http://localhost:7071/api
```

Web app (Node 22):

```bash
cd frontend
npm ci
npm run dev       # http://localhost:5173, demo mode
npm test
```

See [AGENTS.md](AGENTS.md) for running the web app against a local API.

## Deployment
Every pull request to `main` runs the API tests, the web app tests and the build (`checks.yml`).
Merges to `main` that change `frontend/` deploy the website through GitHub Actions. The API
is deployed separately.

## AI usage
See [AI_DISCLOSURE.md](AI_DISCLOSURE.md).

## Status
See [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md).
