# SEO Workflow Manager: Action-Oriented First-Party Data SEO SaaS

**SEO Workflow Manager is a B2B SaaS platform for SEO agencies that replaces third-party SEO estimation with first-party Google Search Console and GA4 data, converting measurable traffic decay into prioritized operational workflows.**

- First-party data blending from Google Search Console and Google Analytics 4.
- Content decay detection for pages losing impressions, clicks, rankings, or sessions.
- Kanban-based workflow management for content refresh and campaign execution.
- Firestore-backed credit ledger for gated enrichment through DataForSEO.
- Organization-level workspace model for agencies managing multiple client campaigns.

## Architecture

```mermaid
graph TD
    GSC["Google Search Console API<br/>Queries, pages, impressions, clicks, CTR, position"]
    GA4["Google Analytics 4 API<br/>Sessions, engagement, conversions, landing-page metrics"]

    OAuth["Google OAuth 2.0<br/>Consent, scopes, access tokens, refresh tokens"]
    Ingestion["Data Ingestion Layer<br/>Scheduled pulls, API normalization, account sync"]
    Workers["FastAPI Python Workers<br/>Background cron jobs, retries, API orchestration"]
    Decay["Content Decay Engine<br/>Traffic-drop scoring, trend comparison, task prioritization"]
    Proxy["External API Proxy<br/>DataForSEO request signing, rate control, response normalization"]
    CreditGate{"Credit Balance<br/>Sufficient?"}

    DB[("Firestore Enterprise<br/>Organizations<br/>Google accounts<br/>GSC/GA4 merged data<br/>Content tasks<br/>Credit ledger")]
    API["FastAPI Application API<br/>REST endpoints, auth verification, task mutations"]
    UI["Next.js App Router<br/>Agency dashboard, OAuth login, Kanban board, reporting UI"]

    DataForSEO["DataForSEO API<br/>SERP, keyword, and ranking enrichment"]
    Stripe["Stripe<br/>Checkout, top-ups, subscriptions"]
    Webhooks["Stripe Webhooks<br/>Payment events, credit grants, ledger reconciliation"]

    UI -->|"OAuth login + authenticated API requests"| API
    API -->|"Start Google OAuth flow"| OAuth
    OAuth -->|"Provider credentials and refresh tokens"| DB

    GSC -->|"First-party search performance data"| Ingestion
    GA4 -->|"First-party analytics data"| Ingestion
    Ingestion -->|"Normalized raw metrics"| Workers
    Workers -->|"Persist imported metrics"| DB
    Workers -->|"Send historical page metrics"| Decay
    Decay -->|"Create and update prioritized tasks"| DB

    API -->|"Read/write tasks, campaigns, reports"| DB
    DB -->|"Task state, merged metrics, credit balance"| API
    API -->|"Kanban data and reporting payloads"| UI

    API -->|"Request enrichment for a task or keyword"| CreditGate
    CreditGate -->|"Yes: debit ledger and proxy request"| Proxy
    CreditGate -->|"No: HTTP 402 top-up required"| UI
    Proxy -->|"Paid enrichment request"| DataForSEO
    DataForSEO -->|"SERP and keyword enrichment response"| Proxy
    Proxy -->|"Store enrichment result and usage debit"| DB

    UI -->|"Open checkout or billing portal"| Stripe
    Stripe -->|"Payment event delivery"| Webhooks
    Webhooks -->|"Verify event and update credit ledger"| API
    API -->|"Credit balance mutation"| DB

    classDef source fill:#1e293b,stroke:#38bdf8,color:#f8fafc,stroke-width:2px;
    classDef backend fill:#0f172a,stroke:#22c55e,color:#f8fafc,stroke-width:2px;
    classDef database fill:#172554,stroke:#818cf8,color:#f8fafc,stroke-width:2px;
    classDef frontend fill:#312e81,stroke:#a78bfa,color:#f8fafc,stroke-width:2px;
    classDef external fill:#334155,stroke:#f59e0b,color:#f8fafc,stroke-width:2px;
    classDef decision fill:#3f2d12,stroke:#facc15,color:#fefce8,stroke-width:2px;
    classDef default color:#f8fafc;

    class GSC,GA4,OAuth source;
    class Ingestion,Workers,Decay,Proxy,API,Webhooks backend;
    class DB database;
    class UI frontend;
    class DataForSEO,Stripe external;
    class CreditGate decision;

    linkStyle default stroke:#94a3b8,stroke-width:2px,color:#f8fafc;
```

## Core Components

| Component            | Technology/Method                                                              |
| -------------------- | ------------------------------------------------------------------------------ |
| Frontend UI          | Next.js App Router / React / Tailwind CSS / Shadcn UI                          |
| Authentication       | Firebase Auth for app login; Google OAuth 2.0 for GSC and GA4 data access      |
| Data Ingestion       | Google Search Console API and Google Analytics 4 API                           |
| Backend API          | FastAPI, Python workers, background cron jobs                                  |
| Content Decay Engine | First-party trend comparison and traffic-drop prioritization                   |
| Database             | Firestore Enterprise in Native mode                                            |
| Kanban Workflow      | Firestore `content_tasks` documents exposed through FastAPI task endpoints     |
| Billing Ledger       | Stripe Checkout, Stripe Webhooks, organization credit-balance document updates |
| External Enrichment  | DataForSEO API gated by Firestore credit-balance checks                        |
| API Authorization    | Firebase ID token verification and organization-scoped access control          |

## Repository structure

```text
seo-workflow-manager/
├── src/
│   ├── components/
│   │   ├── ui/
│   │   ├── app-sidebar.tsx
│   │   ├── page-matrix.tsx
│   │   ├── sitemap-tree.tsx
│   │   ├── stat-card.tsx
│   │   └── traffic-chart.tsx
│   ├── hooks/
│   ├── lib/
│   │   ├── api-client.ts
│   │   ├── firebase.ts
│   │   ├── seo-api.ts
│   │   ├── seo-types.ts
│   │   └── utils.ts
│   ├── app/
│   │   ├── keywords/
│   │   ├── pages/
│   │   ├── settings/
│   │   ├── sitemap/
│   │   ├── layout.tsx
│   │   └── page.tsx
│   └── styles.css
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── tasks.py
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── schemas/
│   │   │   └── content_task.py
│   │   └── main.py
│   ├── .env.example
│   └── pyproject.toml
├── public/
├── .env.example
├── components.json
├── firestore.rules
├── package.json
├── tsconfig.json
├── next.config.ts
├── README.md
└── .gitignore
```
