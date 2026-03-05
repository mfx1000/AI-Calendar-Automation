"""
Usage Reset Scheduler for WhatsApp Calendar Bot

This module handles automatic usage resets:
- Daily usage reset at midnight (00:00)
- Monthly usage reset check at 01:00 daily
"""

import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
from typing import Dict
from database import db
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UsageResetScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.is_running = False

    def start(self):
        """Start the scheduler"""
        if not self.is_running:
            logger.info("🚀 Starting Usage Reset Scheduler...")

            # Schedule daily usage reset at midnight (00:00)
            self.scheduler.add_job(
                func=self._reset_daily_usage,
                trigger=CronTrigger(hour=0, minute=0),
                id='daily_usage_reset',
                name='Reset Daily Usage for All Users',
                replace_existing=True
            )

            # Schedule monthly usage reset check at 01:00
            self.scheduler.add_job(
                func=self._reset_monthly_usage_if_needed,
                trigger=CronTrigger(hour=1, minute=0),
                id='monthly_usage_reset_check',
                name='Check and Reset Monthly Usage',
                replace_existing=True
            )

            # Start the scheduler
            self.scheduler.start()
            self.is_running = True
            logger.info("✅ Usage Reset Scheduler started successfully")

    def stop(self):
        """Stop the scheduler"""
        if self.is_running:
            logger.info("🛑 Stopping Usage Reset Scheduler...")
            self.scheduler.shutdown()
            self.is_running = False
            logger.info("✅ Usage Reset Scheduler stopped")

    async def _reset_daily_usage(self):
        """Reset daily usage for all users at midnight"""
        try:
            logger.info("🌅 Starting daily usage reset for all users...")

            success = await db.reset_daily_usage_all_users()

            if success:
                logger.info("✅ Daily usage reset completed successfully")
            else:
                logger.error("❌ Daily usage reset failed")

        except Exception as e:
            logger.error(f"❌ Error during daily usage reset: {e}")

    async def _reset_monthly_usage_if_needed(self):
        """Check and reset monthly usage for users whose billing cycles have completed"""
        try:
            logger.info("📅 Starting monthly usage reset check...")

            result = await db.reset_all_usage_if_needed()
            users_reset = result.get("users_reset", 0)

            if users_reset > 0:
                logger.info(f"✅ Monthly usage reset completed for {users_reset} users")
            else:
                logger.info("ℹ️  No users needed monthly usage reset")

        except Exception as e:
            logger.error(f"❌ Error during monthly usage reset: {e}")

    async def manual_reset_daily_usage(self) -> bool:
        """Manually trigger daily usage reset (for testing)"""
        try:
            logger.info("🔧 Manual daily usage reset triggered...")
            success = await db.reset_daily_usage_all_users()

            if success:
                logger.info("✅ Manual daily usage reset completed")
                return True
            else:
                logger.error("❌ Manual daily usage reset failed")
                return False

        except Exception as e:
            logger.error(f"❌ Error during manual daily reset: {e}")
            return False

    async def manual_reset_monthly_usage(self) -> Dict[str, int]:
        """Manually trigger monthly usage reset check (for testing)"""
        try:
            logger.info("🔧 Manual monthly usage reset check triggered...")
            result = await db.reset_all_usage_if_needed()
            users_reset = result.get("users_reset", 0)

            logger.info(f"✅ Manual monthly usage reset check completed for {users_reset} users")
            return result

        except Exception as e:
            logger.error(f"❌ Error during manual monthly reset: {e}")
            return {"users_reset": 0}

# Global scheduler instance
usage_scheduler = UsageResetScheduler()

# Convenience functions for testing
async def test_daily_reset():
    """Test function for manual daily reset"""
    return await usage_scheduler.manual_reset_daily_usage()

async def test_monthly_reset():
    """Test function for manual monthly reset"""
    return await usage_scheduler.manual_reset_monthly_usage()
