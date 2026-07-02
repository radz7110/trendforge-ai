# TrendForge AI — Setup Guide

## Prerequisites

- **Python 3.12+** — The project uses modern Python features
- **Node.js 20+** — For the React frontend
- **Git** — Version control
- **API Keys** — Reddit and OpenWeatherMap (free tiers)

## Step-by-Step Setup

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/trendforge-ai.git
cd trendforge-ai
```

### 2. Python Virtual Environment

```bash
# Create venv (--without-pip if python3-venv is not installed)
python3 -m venv .venv --without-pip
curl -sS https://bootstrap.pypa.io/get-pip.py | .venv/bin/python3

# Activate
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -e ".[dev]"
```

### 4. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and fill in:
- `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET` from https://www.reddit.com/prefs/apps
- `OPENWEATHERMAP_API_KEY` from https://openweathermap.org/api
- Leave `DATABASE_URL` as default for local SQLite

### 5. Initialize Database

```bash
alembic -c apps/warehouse/alembic.ini upgrade head
```

### 6. Start the Backend

```bash
make run-api
# or: uvicorn apps.api.main:app --reload
```

The API is available at http://localhost:8000
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### 7. Start the Frontend

```bash
cd apps/frontend
npm install
npm run dev
```

The dashboard is at http://localhost:5173

### 8. Run a Test Ingestion

```bash
# Run Google Trends collector once
python -m apps.ingestion.scheduler --run-once google_trends

# Run all collectors
python -m apps.ingestion.scheduler --run-once all
```

## Troubleshooting

### "externally-managed-environment" error
Use `python3 -m venv .venv --without-pip` and bootstrap pip manually.

### "No module named pip"
Run: `curl -sS https://bootstrap.pypa.io/get-pip.py | .venv/bin/python3`

### Reddit API errors
Ensure your Reddit app is created as a "script" type app at https://www.reddit.com/prefs/apps

### pytrends rate limiting
Google Trends rate-limits aggressively. The collector includes exponential backoff. If you see errors, wait a few minutes between runs.
