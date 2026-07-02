# TrendForge AI

**AI-Powered Fashion Intelligence Platform**

TrendForge AI enables fashion brands, retailers, and merchandising teams to make data-driven decisions across the entire product lifecycle. The platform integrates data from internal business systems with external sources (social media, search trends, weather) to provide actionable insights through machine learning, computer vision, and natural language processing.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    TrendForge AI                         │
├───────────┬───────────┬───────────┬──────────┬─────────┤
│  Trend    │  Demand   │  Return   │  Outfit  │  LLM    │
│Prediction │Forecasting│  Intel    │   Recs   │Assistant│
├───────────┴───────────┴───────────┴──────────┴─────────┤
│              FastAPI + React Dashboard                   │
├─────────────────────────────────────────────────────────┤
│              Data Ingestion Layer                        │
│    Google Trends  │  Reddit  │  OpenWeatherMap           │
├─────────────────────────────────────────────────────────┤
│              Data Warehouse (SQLite / PostgreSQL)        │
└─────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- Git

### Setup

```bash
# Clone the repository
git clone https://github.com/your-username/trendforge-ai.git
cd trendforge-ai

# Create and activate virtual environment
python3 -m venv .venv --without-pip
curl -sS https://bootstrap.pypa.io/get-pip.py | .venv/bin/python3
source .venv/bin/activate

# Install Python dependencies
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Edit .env with your API keys (see .env.example for details)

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

| Service | Required | Get From |
|---------|----------|----------|
| Reddit API | Yes | https://www.reddit.com/prefs/apps |
| OpenWeatherMap | Yes | https://openweathermap.org/api |
| Google Trends | No | Uses pytrends (no key needed) |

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
│   ├── ingestion/      # Data collection pipelines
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

| Module | Status | Description |
|--------|--------|-------------|
| Data Ingestion | ✅ Phase 1 | Google Trends, Reddit, Weather collectors |
| Trend Prediction | 🔜 Phase 2 | NLP + time-series trend detection |
| Demand Forecasting | 🔜 Phase 2 | Prophet, LSTM, XGBoost forecasting |
| Return Intelligence | 🔜 Phase 3 | Classification + anomaly detection |
| Outfit Recommendations | 🔜 Phase 3 | Computer vision + similarity search |
| LLM Assistant | 🔜 Phase 4 | RAG + Agentic AI for business queries |

## Tech Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Alembic
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Recharts
- **ML/AI:** scikit-learn, XGBoost, Prophet, PyTorch, Transformers
- **Data:** Pandas, NumPy, SciPy, NLTK, OpenCV
- **Infra:** SQLite (dev), PostgreSQL (prod), GitHub Actions

## License

MIT — see [LICENSE](LICENSE) for details.
