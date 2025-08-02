#!/usr/bin/env python3
"""
Main entry point for the crypto trading bot
Handles initialization, module orchestration and graceful shutdown
"""

import asyncio
import signal
import sys
from pathlib import Path
from typing import Optional

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.bot_engine import BotEngine
from utils.logger import get_logger, initialize_logging

# Global bot instance for signal handling
bot_instance: Optional[BotEngine] = None
logger = None


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    global bot_instance
    logger.warning(f"Received signal {signum}, initiating graceful shutdown...")
    
    if bot_instance:
        asyncio.create_task(bot_instance.shutdown())
    else:
        sys.exit(0)


async def main():
    """Main entry point with sequential startup"""
    global bot_instance, logger
    
    # Initialize logger first
    initialize_logging()
    logger = get_logger("TradingBot")
    logger.info("🚀 Starting Crypto Trading Bot...")
    
    try:
        # Initialize bot engine
        logger.info("🤖 Initializing bot engine...")
        bot_instance = BotEngine()
        
        # Register signal handlers
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        if sys.platform == "win32":
            signal.signal(signal.SIGBREAK, signal_handler)
        
        # Start the bot
        logger.info("✅ Starting bot engine...")
        await bot_instance.start()
        
        # Keep running until shutdown
        while bot_instance.is_running():
            await asyncio.sleep(1)
        
    except KeyboardInterrupt:
        logger.warning("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"Fatal error in main: {e}", exc_info=True)
        sys.exit(1)
    finally:
        if bot_instance:
            await bot_instance.shutdown()
        logger.info("👋 Bot shutdown complete")


if __name__ == "__main__":
    # Run the async main function
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutdown requested... cleaning up")
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)
