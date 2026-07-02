# TrendForge AI — API Reference

## Base URL

```
http://localhost:8000
```

## Endpoints

### Health Check

```http
GET /health
GET /api/v1/health
```

**Response:**
```json
{
  "status": "ok",
  "version": "0.1.0",
  "environment": "development"
}
```

---

### Ingestion

#### Trigger Collection Run

```http
POST /api/v1/ingestion/trigger/{collector}
```

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| collector | string | `google_trends`, `reddit`, `weather`, or `all` |

**Response:**
```json
{
  "status": "triggered",
  "collector": "reddit",
  "message": "Collector 'reddit' started"
}
```

#### Get All Collector Statuses

```http
GET /api/v1/ingestion/status
```

**Response:**
```json
[
  {
    "name": "google_trends",
    "last_run_at": "2026-07-02T15:30:00Z",
    "last_success_at": "2026-07-02T15:30:05Z",
    "last_error": null,
    "records_collected": 1250,
    "is_running": false
  }
]
```

#### Get Single Collector Status

```http
GET /api/v1/ingestion/status/{collector}
```

---

## Future Endpoints (Phase 2+)

### Trends
```
GET  /api/v1/trends                — List trending keywords
GET  /api/v1/trends/{keyword}      — Trend details + forecast
POST /api/v1/trends/analyze        — Analyze text for trend signals
```

### Demand Forecasting
```
GET  /api/v1/forecast/{sku}          — SKU-level demand forecast
POST /api/v1/forecast/batch          — Batch forecast for multiple SKUs
GET  /api/v1/forecast/accuracy       — Forecast accuracy metrics
```

### Return Intelligence
```
GET  /api/v1/returns/predict/{sale_id}   — Return probability for a sale
POST /api/v1/returns/analyze/batch      — Batch return prediction
GET  /api/v1/returns/insights            — Return pattern insights
```

### Recommendations
```
GET  /api/v1/recommendations/similar/{product_id}   — Similar products
POST /api/v1/recommendations/outfit                  — Complete the look
GET  /api/v1/recommendations/trending                — Trending styles
```

### Assistant
```
POST /api/v1/assistant/query       — Natural language query
POST /api/v1/assistant/insights    — Generate executive summary
GET  /api/v1/assistant/conversations/{id}  — Conversation history
```
