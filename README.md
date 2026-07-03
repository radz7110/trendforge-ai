# TrendForge AI

**AI-Powered Fashion Intelligence Platform**

TrendForge AI enables fashion brands, retailers, and merchandising teams to make data-driven decisions across the entire product lifecycle. The platform integrates data from internal business systems with external sources (search trends, news, social media, research, weather) to provide actionable insights through machine learning, computer vision, and natural language processing.

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                     TrendForge AI                         │
├──────────┬──────────┬──────────┬───────────┬────────────┤
│  Trend   │  Demand  │  Return  │  Outfit   │    LLM     │
│Prediction│Forecasting│  Intel  │   Recs    │ Assistant  │
├──────────┴──────────┴──────────┴───────────┴────────────┤
│               FastAPI + React Dashboard                   │
├──────────────────────────────────────────────────────────┤
│               Data Ingestion Layer (6 sources)            │
│   Google Trends │ Google News │ RSS │ HN │ arXiv │ Stack  │
│                            Exchange                       │
├──────────────────────────────────────────────────────────┤
│               Data Warehouse (SQLite / PostgreSQL)        │
└──────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- Git

### Setup

```bash
# Clone the repository
git clone https://github.com/radz7110/trendforge-ai.git
cd trendforge-ai

# Create and activate virtual environment
python3 -m venv .venv --without-pip
curl -sS https://bootstrap.pypa.io/get-pip.py | .venv/bin/python3
source .venv/bin/activate

# Install Python dependencies
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Most collectors need no API keys — see .env.example for optional keys

# Run database migrations
alembic -c apps/warehouse/alembic.ini upgrade head

# Start the API server
make run-api

# In another terminal, start the frontend
cd apps/frontend
npm install
npm run dev
```

### API Keys

Six of the seven data sources require no API keys — they work immediately out of the box.

| Service | Key Required? | Get From |
|---------|--------------|----------|
| Google Trends | No | Uses pytrends library |
| Google News | No | Public RSS feeds |
| RSS Feeds (Vogue, Hypebeast, WWD, etc.) | No | Public RSS feeds |
| Hacker News | No | Free Algolia HN API |
| arXiv | No | Free arXiv API |
| Stack Exchange | No | Free Stack Exchange API |
| OpenWeatherMap | Yes (free tier) | https://openweathermap.org/api |
| Reddit | Restricted | Currently unavailable |

### Development Commands

```bash
make install       # Install dependencies
make lint          # Run ruff linter
make format        # Format code
make test          # Run tests
make run-api       # Start FastAPI server
make run-scheduler # Start data ingestion scheduler
```

## Project Structure

```
trendforge-ai/
├── apps/
│   ├── api/            # FastAPI backend
│   ├── ingestion/      # Data collection pipelines (7 collectors)
│   ├── warehouse/      # Database models & migrations
│   └── frontend/       # React + Vite dashboard
├── modules/            # ML/AI intelligence modules
│   ├── trends/         # Trend prediction engine
│   ├── forecasting/    # Demand forecasting
│   ├── returns/        # Return intelligence
│   ├── recommendations/# Outfit recommendations
│   └── assistant/      # LLM fashion assistant
├── shared/             # Shared utilities
├── notebooks/          # Jupyter notebooks
├── data/               # Local data store (gitignored)
└── docs/               # Documentation
```

## Intelligence Modules

| Module | Phase | Description |
|--------|-------|-------------|
| Data Ingestion | [x] Phase 1 | Google Trends, Google News, RSS Feeds, Hacker News, arXiv, Stack Exchange |
| Trend Prediction | [ ] Phase 2 | NLP + time-series trend detection from 4,300+ data points |
| Demand Forecasting | [ ] Phase 2 | Prophet, LSTM, XGBoost forecasting by SKU, category, region |
| Return Intelligence | [ ] Phase 3 | Classification + anomaly detection for returns and fraud |
| Outfit Recommendations | [ ] Phase 3 | Computer vision + similarity search for outfit completion |
| LLM Assistant | [ ] Phase 4 | RAG + Agentic AI for natural language business queries |

## Data Sources

| Collector | Records | Schedule | Auth |
|-----------|---------|----------|------|
| Google Trends | 2,045 | Daily 3am | None |
| Google News | 1,540 | Every 3h | None |
| Hacker News | 315 | Every 6h | None |
| Stack Exchange | 206 | Every 8h | None |
| arXiv Papers | 129 | Daily 6am | None |
| RSS Feeds | 68 | Every 4h | None |

**Total: 4,303 real records collected across 6 free, zero-auth data sources.**

## Tech Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Alembic
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Recharts
- **ML/AI:** scikit-learn, XGBoost, Prophet, PyTorch, Transformers
- **Data:** Pandas, NumPy, SciPy, NLTK, OpenCV
- **Infra:** SQLite (dev), PostgreSQL (prod), GitHub Actions

## License

MIT — see [LICENSE](LICENSE) for details.
