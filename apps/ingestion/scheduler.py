"""TrendForge AI — Data collection scheduler.

Runs collectors on cron-like schedules using APScheduler.
Supports one-off runs and persistent scheduling.
"""

import asyncio
import sys
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from apps.ingestion.arxiv import ArxivCollector
from apps.ingestion.google_news import GoogleNewsCollector
from apps.ingestion.google_trends import GoogleTrendsCollector
from apps.ingestion.hackernews import HackerNewsCollector
from apps.ingestion.reddit import RedditCollector
from apps.ingestion.rss_feeds import RSSFeedCollector
from apps.ingestion.stackexchange import StackExchangeCollector
from apps.ingestion.weather import WeatherCollector
from shared.config import settings
from shared.logging import get_logger, setup_logging

logger = get_logger(__name__)

# ── Collector Registry ───────────────────────────────────────

COLLECTORS = {
    "google_trends": GoogleTrendsCollector,
    "rss_feeds": RSSFeedCollector,
    "google_news": GoogleNewsCollector,
    "hackernews": HackerNewsCollector,
    "arxiv": ArxivCollector,
    "stackexchange": StackExchangeCollector,
    "weather": WeatherCollector,
    "reddit": RedditCollector,  # Requires API keys
}

# Default schedules (cron expressions)
DEFAULT_SCHEDULES = {
    "google_trends": {"hour": 3, "minute": 0},  # Daily at 3am
    "rss_feeds": {"hour": "*/4"},  # Every 4 hours
    "google_news": {"hour": "*/3"},  # Every 3 hours
    "hackernews": {"hour": "*/6"},  # Every 6 hours
    "arxiv": {"hour": 6, "minute": 0},  # Daily at 6am
    "stackexchange": {"hour": "*/8"},  # Every 8 hours
    "weather": {"hour": 2, "minute": 0},  # Daily at 2am
}


# ── Scheduler ────────────────────────────────────────────────


def create_scheduler() -> AsyncIOScheduler:
    """Create and configure the APScheduler with all collector jobs."""
    scheduler = AsyncIOScheduler()

    for name, schedule in DEFAULT_SCHEDULES.items():
        trigger = CronTrigger(**schedule)
        scheduler.add_job(
            run_collector_job,
            trigger=trigger,
            args=[name],
            id=f"collect_{name}",
            name=f"Collect {name}",
            replace_existing=True,
        )
        logger.info(f"Scheduled {name}: {schedule}")

    return scheduler


async def run_collector_job(name: str) -> None:
    """Execute a single collector by name. Called by the scheduler."""
    logger.info(f"Job started: {name}")
    try:
        collector_class = COLLECTORS[name]
        collector = collector_class()
        count = await collector.run()
        logger.info(
            f"Job completed: {name} — {count} records at "
            f"{datetime.utcnow().isoformat()}"
        )
    except Exception as exc:
        logger.error(f"Job failed: {name} — {exc}")


async def run_once(name: str) -> int:
    """Run a collector once (for CLI usage or API triggers).

    Args:
        name: Collector name (google_trends, reddit, weather, or all).

    Returns:
        Total number of records collected.
    """
    if name == "all":
        total = 0
        for collector_name in COLLECTORS:
            count = await run_once(collector_name)
            total += count
        return total

    if name not in COLLECTORS:
        logger.error(f"Unknown collector: {name}. Options: {list(COLLECTORS)}, all")
        return 0

    collector_class = COLLECTORS[name]
    collector = collector_class()
    return await collector.run()


def start_scheduler() -> None:
    """Start the scheduler (blocking). Use as CLI entry point."""
    setup_logging(settings.log_level)
    logger.info("Starting TrendForge AI ingestion scheduler")

    scheduler = create_scheduler()
    scheduler.start()

    logger.info("Scheduler running. Press Ctrl+C to stop.")

    try:
        asyncio.get_event_loop().run_forever()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped")
        scheduler.shutdown(wait=False)


# ── CLI Entry Point ──────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--run-once":
        collector_name = sys.argv[2] if len(sys.argv) > 2 else "all"
        count = asyncio.run(run_once(collector_name))
        logger.info(f"One-off run complete: {count} records")
        print(f"✓ Collected {count} records from '{collector_name}'")
    else:
        start_scheduler()
