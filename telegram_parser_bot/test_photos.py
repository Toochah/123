#!/usr/bin/env python3
"""
Test script to demonstrate the photo saving functionality of the Telegram Parser Bot.
"""

import asyncio
import os
from main import TelegramParserBot


async def test_photo_functionality():
    """Test the photo saving functionality."""
    print("Testing photo functionality...")
    
    # Create bot instance
    bot = TelegramParserBot()
    
    # Initialize database
    bot.init_database()
    
    print("Database initialized with photo support.")
    print(f"Photos will be saved to: {os.path.abspath('photos')}")
    
    # Check if photos directory exists
    if not os.path.exists("photos"):
        os.makedirs("photos")
        print("Created 'photos' directory.")
    
    print("Photo functionality test completed.")


if __name__ == "__main__":
    asyncio.run(test_photo_functionality())