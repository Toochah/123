#!/usr/bin/env python3
"""
Configuration module for the Telegram Parser Bot.
Handles loading environment variables and settings.
"""

import os
from typing import List
from dotenv import load_dotenv


class Config:
    """Configuration class to manage bot settings."""
    
    def __init__(self):
        # Load environment variables from .env file
        load_dotenv()
        
        # Telegram API configuration
        self.api_id = self._get_required_env('API_ID')
        self.api_hash = self._get_required_env('API_HASH')
        self.phone_number = self._get_required_env('PHONE_NUMBER')
        self.bot_token = os.getenv('BOT_TOKEN')  # Optional
        
        # Database configuration
        self.db_path = os.getenv('DB_PATH', 'tasks.db')
        
        # Chat monitoring configuration
        chats_str = os.getenv('CHATS_TO_MONITOR', '')
        self.chats_to_monitor = [chat.strip() for chat in chats_str.split(',') if chat.strip()]
        
        # Parsing configuration
        self.parsing_interval_minutes = int(os.getenv('PARSING_INTERVAL_MINUTES', '60'))
        self.message_limit = int(os.getenv('MESSAGE_LIMIT', '100'))
        
        # Task creation configuration
        keywords_str = os.getenv('TASK_KEYWORDS', 'задача,task,нужно сделать,need to do,do,complete')
        self.task_keywords = [keyword.strip() for keyword in keywords_str.split(',') if keyword.strip()]

    def _get_required_env(self, key: str) -> str:
        """Get a required environment variable or raise an error."""
        value = os.getenv(key)
        if not value:
            raise ValueError(f"Required environment variable {key} is not set")
        return value
    
    def validate(self):
        """Validate the configuration."""
        errors = []
        
        if not self.api_id.isdigit():
            errors.append("API_ID must be a number")
        
        if len(self.api_hash) != 32:
            errors.append("API_HASH appears to be invalid (should be 32 characters)")
        
        if not self.phone_number.startswith('+'):
            errors.append("PHONE_NUMBER should start with '+'")
        
        if not self.chats_to_monitor:
            errors.append("CHATS_TO_MONITOR is empty - no chats will be monitored")
        
        if self.parsing_interval_minutes <= 0:
            errors.append("PARSING_INTERVAL_MINUTES must be positive")
        
        if self.message_limit <= 0:
            errors.append("MESSAGE_LIMIT must be positive")
        
        if not self.task_keywords:
            errors.append("TASK_KEYWORDS is empty - no tasks will be created")
        
        if errors:
            raise ValueError("Configuration validation failed:\n" + "\n".join(errors))


def get_config():
    """Get the singleton config instance."""
    if not hasattr(get_config, '_config'):
        get_config._config = Config()
        get_config._config.validate()
    return get_config._config


if __name__ == "__main__":
    # Test configuration loading
    try:
        config = get_config()
        print("Configuration loaded successfully!")
        print(f"API ID: {config.api_id}")
        print(f"Phone Number: {config.phone_number}")
        print(f"Chats to Monitor: {config.chats_to_monitor}")
        print(f"Parsing Interval: {config.parsing_interval_minutes} minutes")
        print(f"Task Keywords: {config.task_keywords}")
    except ValueError as e:
        print(f"Configuration error: {e}")