#!/bin/bash

# Run script for Telegram Parser Bot

echo "Starting Telegram Parser Bot..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Error: .env file not found. Please run setup.sh first and configure your .env file."
    exit 1
fi

# Run the bot
python main.py