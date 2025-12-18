#!/bin/bash

# Setup script for Telegram Parser Bot

echo "Setting up Telegram Parser Bot..."

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is not installed. Please install Python 3.7+ first."
    exit 1
fi

# Check if pip is installed
if ! command -v pip &> /dev/null; then
    echo "pip is not installed. Installing pip..."
    python3 -m ensurepip --upgrade
fi

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Check if .env file exists, if not create from example
if [ ! -f .env ]; then
    echo "Creating .env file from example..."
    cp .env.example .env
    echo "Please edit .env file with your configuration before running the bot."
fi

# Create photos directory if it doesn't exist
if [ ! -d "photos" ]; then
    echo "Creating photos directory..."
    mkdir -p photos
fi

echo "Setup completed!"
echo "To run the bot, execute: python main.py"