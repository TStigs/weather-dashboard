# Weather Website Development Plan

## Purpose

This document describes how to evolve the current Streamlit weather dashboard into a public-facing website while preserving the existing data ingestion, validation, statistical calculations, and tests.

The initial migration should remain in this repository. The Streamlit dashboard can stay operational during development and serve as a reference implementation until the website reaches feature parity.

## Project Goals

- Create a responsive website that works well on desktop and mobile devices.
- Provide shareable pages and URLs for cities, years, and analysis settings.
- Replace server-rendered Matplotlib images with interactive browser charts.
- Reuse the existing Python ingestion and statistical logic.
- Keep data updates separate from normal visitor requests.
- Explain the methodology and results in language suitable for non-technical visitors.
- Preserve the existing Streamlit dashboard until the replacement is verified.

## Recommended Architecture

```text
Visitor
   |
   v
Next.js website
   |
   v
FastAPI weather API
   |
   +-- Existing Python statistical functions
   |
   +-- Validated weather data

Scheduled ingestion job
   |
   +-- Open-Meteo API
   |
   +-- Validated weather data
```

### Frontend

Use Next.js, React, and TypeScript for:

- Page layouts and navigation
- City and year selectors
- Responsive summary cards
- Interactive charts
- Loading, empty, and error states
- Shareable URL parameters
- Accessibility and search metadata

Plotly.js is a suitable starting point for interactive line charts, bar charts, and heatmaps. Tailwind CSS or CSS modules can be used for styling; the team should select one approach and use it consistently.

### Backend

Use FastAPI as a thin API layer around the existing Python functions. The backend should:

- Read validated weather data
- Validate incoming query parameters
- Call functions from the statistics module
- Return chart-ready JSON
- Cache repeated calculations when useful
- Never trigger bulk ingestion from a public visitor request

### Data pipeline

Retain the existing Open-Meteo ingestion and validation logic. Run it separately on a schedule, such as once per day. A failed update should not replace the last known valid dataset.

The current CSV files are adequate for the initial website because the dataset is small. A database should be introduced only when there is a demonstrated need, such as substantially more locations, user accounts, custom saved analyses, or expensive queries.

## Proposed Repository Structure

The structure can be introduced gradually rather than through one large reorganization.

```text
weatherDataVis/
├── frontend/                 # Next.js website
├── backend/                  # FastAPI routes and API schemas
├── src/                      # Reusable Python analysis code
│   ├── ingestion.py
│   ├── statistics.py
│   └── validation.py
├── streamlit/                # Streamlit UI after it is moved from app.py
├── data/                     # Validated local datasets
├── tests/                    # Python and API tests
├── app.py                    # Existing dashboard during early migration
├── requirements.txt
└── README.md
```

Do not move existing files solely to achieve this structure at the beginning. Add the frontend and backend first, then reorganize stable components when the benefit outweighs the disruption.

## Suggested Website Pages

### Home (`/`)

- Introduce the project and its purpose.
- Show a small selection of interesting current or historical findings.
- Direct visitors to the weather explorer.

### Explorer (`/explore`)

- Select city, target year, baseline range, smoothing window, and hot-day threshold.
- Display summary statistics and interactive charts.
- Store selections in URL query parameters so an analysis can be bookmarked or shared.

Example:

```text
/explore?city=calgary&year=2024&baselineStart=1980&baselineEnd=2019&window=30&hotDays=25
```

### City pages (`/cities/[city]`)

- Give each city a stable, searchable page.
- Present long-term trends and notable extremes.
- Link into the explorer with the city preselected.

### Comparison (`/compare`)

- Compare two cities or two years.
- Add this after the core single-city explorer is complete.

### Methodology (`/methodology`)

- Define climatology, anomalies, smoothing, precipitation totals, and hot days.
- Document the baseline period and leap-day handling.
- Explain data validation, interpolation, and known limitations.
- Attribute Open-Meteo and its underlying datasets.

### About (`/about`)

- Explain the purpose and history of the project.
- Link to the GitHub repository.

## Initial API Design

The exact response shapes should be documented before frontend implementation. A reasonable starting set of read-only endpoints is:

```text
GET /api/health
GET /api/cities
GET /api/cities/{city}/years
GET /api/cities/{city}/summary
GET /api/cities/{city}/climatology
GET /api/cities/{city}/anomalies
GET /api/cities/{city}/monthly-precipitation
GET /api/cities/{city}/hot-days
```

Analysis endpoints can accept parameters such as:

```text
year
baseline_start
baseline_end
window
hot_day_threshold
```

API responses should include:

- The normalized request parameters
- Units for reported measurements
- The data series needed by the chart
- A data-through date
- A clear error when the requested city or year is unavailable

## Development Phases

### Phase 0: Verify the foundation

- Run the existing tests and record the baseline result.
- Confirm that every configured city has valid, non-empty data.
- Resolve the currently empty `data/calgary.csv` file before relying on Calgary in the website.
- Document how to refresh data locally.
- Add test cases for statistical edge cases, especially leap years and incomplete years.

**Completion criteria:** the existing calculations have a trusted test baseline and all advertised cities have valid data.

### Phase 1: Establish the API

- Create a minimal FastAPI application.
- Add health and city-list endpoints.
- Add one end-to-end analysis endpoint using the existing statistics module.
- Define consistent JSON response and error formats.
- Add API tests.
- Configure allowed frontend origins for local development and production.

**Completion criteria:** an API request can return verified analysis results for one city without using Streamlit.

### Phase 2: Build the website shell

- Create the Next.js frontend with TypeScript.
- Establish typography, colors, spacing, and reusable components.
- Build the site header, footer, navigation, and responsive page layout.
- Add Home, Explorer, Methodology, and About page shells.
- Implement API loading and error states.

**Completion criteria:** visitors can navigate a responsive site and the Explorer can load basic city metadata from the API.

### Phase 3: Migrate one complete analysis path

- Add city, target-year, and baseline controls.
- Add the four summary cards.
- Recreate the temperature-versus-climatology chart with Plotly.js.
- Synchronize selections with URL parameters.
- Compare results against the Streamlit dashboard for the same inputs.

**Completion criteria:** one complete analysis produces results equivalent to Streamlit and can be shared through its URL.

### Phase 4: Reach visualization parity

- Add precipitation climatology.
- Add rolling temperature and precipitation anomalies.
- Add monthly precipitation comparisons.
- Add the hot-day heatmap and long-term trend.
- Add tooltips, legends, accessible labels, and chart download options where useful.

**Completion criteria:** every useful Streamlit visualization has a verified website equivalent.

### Phase 5: Make it a website, not only a dashboard

- Write explanatory text for every visualization.
- Complete city-specific pages.
- Add methodology, data-source, and limitation content.
- Add page titles, descriptions, social previews, and a favicon.
- Test keyboard navigation, color contrast, mobile layouts, and reduced-motion behavior.

**Completion criteria:** the project is understandable and navigable without prior knowledge of the dashboard.

### Phase 6: Automate data updates and deploy

- Run ingestion as a scheduled process rather than from the UI.
- Validate a newly generated dataset before publishing it.
- Preserve the previous valid dataset if ingestion fails.
- Deploy the frontend and API.
- Configure production environment variables and allowed origins.
- Add basic availability and error monitoring.
- Document rollback and recovery procedures.

**Completion criteria:** the production website is reliably deployed and receives controlled data updates without visitor intervention.

### Phase 7: Retire or preserve Streamlit

- Run final side-by-side acceptance checks.
- Decide whether Streamlit remains an internal analysis tool or is archived.
- Remove duplicated UI dependencies only after the decision is made.
- Update the main README to make the website the primary entry point.

**Completion criteria:** there is one clearly documented primary product, with no ambiguous or unsupported duplicate experience.

## Git Workflow

Keep the migration in this repository and use focused branches. For example:

```text
feature/api-foundation
feature/frontend-shell
feature/climatology-chart
fix/calgary-ingestion
docs/methodology
```

For each unit of work:

1. Create a focused branch from the current main branch.
2. Make one coherent change.
3. Add or update the relevant tests.
4. Run the available Python and frontend checks locally.
5. Compare analytical output with the established baseline when calculations are involved.
6. Open a pull request explaining the user-visible result and how it was verified.
7. Merge only after the checks pass and the change is reviewable.

Avoid keeping the entire migration on one long-running branch. Small, independently verifiable changes will be easier to review and recover.

## Testing Strategy

### Python calculation tests

- Continue unit testing all statistical functions.
- Add tests for empty data, missing months, incomplete current years, leap years, and zero climatology values.
- Treat changes to established results as deliberate migrations requiring explanation.

### API tests

- Test parameter validation and error responses.
- Test supported and unsupported cities and years.
- Verify units, response fields, and data-through dates.
- Confirm API results match direct calls to the statistics module.

### Frontend tests

- Test selectors, URL-state synchronization, loading states, and failures.
- Test important components at narrow and wide viewport sizes.
- Verify chart configuration from representative API responses.

### End-to-end tests

- Open the Explorer, change settings, and verify the displayed results.
- Reload a shared URL and confirm the same selections are restored.
- Verify unavailable data is explained rather than silently displayed as zero.

## Data and Calculation Rules to Document

Before publishing the website, agree on and document:

- Whether the target year may be included in its own baseline.
- How February 29 is aligned with non-leap years.
- How incomplete current years affect annual summaries.
- Whether a hot day means `>` or `>=` the selected threshold.
- How missing values are interpolated and disclosed.
- How zero or missing climatology values affect percentage differences.
- Whether positive precipitation differences should be described as favorable or simply as wetter.
- The exact date through which the data is complete.

These rules affect interpretation and should be consistent across the API, charts, tests, and methodology page.

## Performance Guidelines

- Do not send every historical observation when a chart only needs an aggregate series.
- Cache repeated read-only API results using their city and analysis parameters.
- Return numeric data as JSON and let the browser render interactive charts.
- Avoid calculating every possible city and baseline combination during a normal page load.
- Measure performance before introducing a database or more complex infrastructure.

## Security and Reliability Guidelines

- Keep ingestion and administrative actions out of the public API.
- Validate city names, years, ranges, windows, and thresholds on the server.
- Allow only known production and development origins in CORS configuration.
- Do not expose secrets in frontend environment variables.
- Add timeouts and clear failure handling for external API calls.
- Publish new datasets only after validation succeeds.

## Initial Product Backlog

Work should begin with the smallest vertical slice that proves the architecture:

1. Repair and verify Calgary data.
2. Strengthen calculation edge-case tests.
3. Add a FastAPI health endpoint.
4. Add cities and available-years endpoints.
5. Add a summary endpoint for one city and year.
6. Create the Next.js shell and Explorer route.
7. Connect city and year controls to the API.
8. Render summary cards.
9. Render one interactive climatology chart.
10. Verify it against Streamlit before migrating additional charts.

## Definition of Done for the Website Migration

The migration is complete when:

- All supported cities have valid data or are clearly marked unavailable.
- Core calculations are covered by automated tests.
- Website results match the verified Python analysis.
- Every important analysis has a responsive, interactive presentation.
- Selected analyses can be bookmarked and shared.
- Methodology, sources, units, freshness, and limitations are visible.
- Data ingestion runs independently and fails safely.
- Production deployment, monitoring, and recovery are documented.
- The role of the original Streamlit dashboard has been explicitly decided.

## Decisions to Revisit Later

The following choices should remain open until there is evidence they are needed:

- Replacing CSV storage with PostgreSQL
- Splitting the frontend and backend into separate repositories
- Supporting user accounts or saved analyses
- Expanding to arbitrary geographic coordinates
- Adding real-time forecasts alongside historical analysis
- Publishing the statistics code as a separate Python package

Starting with one repository and a clear separation between frontend, API, analysis, and ingestion provides room for each of these changes without requiring them prematurely.
