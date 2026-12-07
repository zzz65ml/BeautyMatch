# BeautyMatch Development Plan

## Product scope

Build a responsive English/Chinese web application that uses a user's consented selfie to estimate makeup-relevant visible features, then explains matches to creator/tutorial content and cosmetics within a stated budget.

### In scope

- Guest landing page and account registration/sign-in.
- Member selfie submission, analysis report, style selection, creator/tutorial/product recommendations, budget filters, history, and favorites.
- Admin management of users, creators, tutorials, products, tags, prices, alternatives, and shopping URLs.
- Human-readable match explanations, source/provenance labels, and confidence/coverage indicators.
- Authorized creator content and external shopping links only.

### Explicitly out of scope

- Facial identity recognition, face search, or identity templates.
- Attractiveness, personality, ethnicity, health, or other sensitive-trait inference.
- Seasonal personal-color classification and virtual color draping.
- Internal payment, checkout, or order management.
- Unauthorized large-scale scraping.

## Delivery phases

| Phase | Goal | Deliverables and exit checks |
|---|---|---|
| 1. Planning and initialization | Establish product blueprint and runnable monorepo foundation | Plan/architecture/data/API/checklist docs; Next.js and FastAPI skeletons; health endpoint test; local run instructions |
| 2. Facial-analysis and matching proof of concept | Validate measurable makeup-relevant features and explainable ranking before full website work | Consent-aware upload/validation; MediaPipe landmarks and OpenCV/NumPy color/geometric extraction; feature schema; confidence/coverage handling; deterministic weighted matching; synthetic/unit fixtures; documented limitations |
| 3. Persistence and authentication | Add PostgreSQL, SQLAlchemy models/migrations, user sessions, ownership and deletion controls | Role-aware auth; schema migrations; analysis metadata persistence; authorization and retention tests |
| 4. Authorized catalog and matching API | Manage creator/tutorial/product catalog and integrate recommendation results | Admin CRUD; provenance and verification; style/creator/tutorial/product APIs; budget and alternative filters; YouTube integration behind env-configured credentials |
| 5. Member web experience | Implement user flows with accessible bilingual responsive UI | Landing/auth/upload/report/style/results/budget/history/favorites; API integration; loading/error/empty states |
| 6. Admin experience and data operations | Complete controlled catalog/user management | Admin UI, validation, audit-relevant data provenance, demo-data labeling |
| 7. Quality, privacy, and release readiness | Validate behavior and document operational boundaries | Pytest/Playwright suites; accessibility and security checks; deployment configuration; threat/privacy review; final documentation and reproducible demo |

Phase 2 is intentionally the first feature phase: do not build broad catalog/UI functionality before the analysis and matching proof of concept demonstrates useful, measurable inputs and explainable outputs.

## Phase 1 implementation plan

1. Establish the folder layout and document decisions, data entities, API contracts, and completion gates.
2. Create a minimal FastAPI app with a versioned health endpoint and a focused test.
3. Create a minimal Next.js TypeScript/Tailwind app with bilingual introductory content and a configurable backend URL.
4. Add environment examples and ignore local credentials, uploads, build output, and virtual environments.
5. Install only declared project dependencies, run the focused backend test and frontend production build, and report actual results.

## Repository structure

```text
BeautyMatch/
├── backend/
│   ├── app/
│   │   ├── api/                 # Versioned route handlers (to be added)
│   │   ├── core/                # Settings, errors, security (to be added)
│   │   ├── models/              # SQLAlchemy entities (to be added)
│   │   ├── schemas/             # Pydantic request/response types (to be added)
│   │   ├── services/
│   │   │   ├── analysis/        # Vision feature extraction (priority phase)
│   │   │   └── matching/        # Explainable scoring (priority phase)
│   │   └── main.py              # FastAPI app entry point
│   ├── tests/                   # Pytest unit and API tests
│   ├── .env.example
│   └── pyproject.toml
├── frontend/
│   ├── src/app/                 # Next.js routes and global styles
│   ├── src/components/          # Reusable accessible UI (to be added)
│   ├── src/lib/                 # API client and locale helpers (to be added)
│   ├── public/
│   └── package.json
├── docs/                        # Product/architecture/data/API/checklist docs
├── .gitignore
└── README.md
```

Directories marked “to be added” should be created when their phase begins rather than filled with empty placeholders.

## Initial assumptions and decisions

- The backend is the source of truth for analysis, recommendation scoring, authorization, and catalog data.
- Original images are transient by default. Persist only the minimum feature/report data needed for saved history; image retention requires an explicit future product decision and consent.
- Use PostgreSQL for durable application data. Local development may use a developer-managed PostgreSQL instance; tests should isolate from real user data.
- Model results are estimates affected by image quality, illumination, makeup, occlusion, and model limitations. Do not state accuracy until measured on an appropriate, consented evaluation set.
- Missing/low-confidence feature dimensions are excluded from a component comparison and surfaced in the response. Do not silently impute them. If a score component cannot be computed, do not produce a misleading overall ranking.
- Style similarity is a structured preference/catalog comparison, not a learned claim about creator identity.
- Demonstration catalog rows and external/verified data must be clearly distinguished with source and verification metadata.

## Acceptance criteria for later feature phases

- Invalid, oversized, unsupported, or face-not-detected uploads return actionable errors and do not persist a misleading report.
- Analysis response provides versioned, typed feature values, confidence/coverage, limitations, and suggested makeup color families; it never includes an identity embedding.
- The final score follows `0.7 × facial_feature_similarity + 0.3 × makeup_style_similarity` when both components are available, with component values and explanations returned to the client.
- Budget filtering uses explicit currency and comparable price fields; missing prices are clearly marked rather than treated as free.
- Recommendations include source/provenance and distinguish creator-confirmed product use from editorial or demo associations.
- Protected resources are scoped to their owner or authorized admin; users can manage/delete their history according to the retention policy.
- All user-facing workflows are localized in English and Chinese and support mobile layouts.
