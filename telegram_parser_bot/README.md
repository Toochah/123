# Telegram Parser Bot

A Telegram bot that parses chat messages, collects reports, and creates tasks for personnel based on keywords found in messages.

## Features

- Parses Telegram chats and channels for specific keywords
- Automatically creates tasks when certain keywords are detected
- Stores parsed messages in reports database
- Downloads and stores photos from messages to local folder
- Tracks photo information in separate database table
- Provides utilities for managing tasks and generating reports
- Tracks task status and priorities

## Requirements

- Python 3.7+
- Telegram API credentials (get from https://my.telegram.org)
- A phone number associated with a Telegram account

## Installation

1. Clone this repository or copy the files
2. Install the required packages:

```bash
pip install -r requirements.txt
```

3. Copy the `.env.example` file to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:
- `API_ID` and `API_HASH` from https://my.telegram.org
- `PHONE_NUMBER` associated with your Telegram account
- `BOT_TOKEN` from @BotFather (optional, for bot functionality)

## Configuration

In the `.env` file, configure:
- `CHATS_TO_MONITOR`: Comma-separated list of chats/channels to monitor
- `PARSING_INTERVAL_MINUTES`: How often to check for new messages (in minutes)
- `TASK_KEYWORDS`: Keywords that trigger task creation

## Usage

1. Run the main bot:

```bash
python main.py
```

2. On first run, you'll be prompted to enter the authentication code sent to your Telegram account

3. The bot will continuously monitor the specified chats and create tasks when keywords are detected

## Utilities

To view task summaries:

```bash
python utils.py
```

To export tasks or reports to JSON:

```python
from utils import TaskManager

tm = TaskManager()
print(tm.export_tasks_to_json())  # Export tasks to JSON
print(tm.export_reports_to_json())  # Export reports to JSON
```

## Database Schema

The bot uses SQLite to store data in `tasks.db`:

### Tasks Table
- `id`: Task ID
- `title`: Task title
- `description`: Task description
- `assigned_to`: Who the task is assigned to
- `status`: Task status (pending, in_progress, completed)
- `priority`: Task priority (low, medium, high)
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp
- `due_date`: Due date for the task

### Reports Table
- `id`: Report ID
- `chat_id`: Source chat ID
- `message_id`: Original message ID
- `sender_id`: Sender ID
- `content`: Original message content
- `parsed_at`: Parsing timestamp
- `keywords`: Keywords found in the message
- `photo_path`: Path to downloaded photo (if message contained a photo)

### Photos Table
- `id`: Photo ID
- `message_id`: Original message ID that contained the photo
- `chat_id`: Source chat ID
- `file_path`: Local path to the downloaded photo
- `file_size`: Size of the photo file in bytes
- `date_downloaded`: Timestamp when the photo was downloaded

## Keywords Detection

The bot looks for these keywords in messages to create tasks:
- Russian: 'задача', 'нужно сделать', 'нужно выполнить', 'сделать', 'выполнить', 'необходимо', 'создать', 'подготовить', 'обновить', 'исправить', 'отчет'
- English: 'task', 'do', 'complete', 'make', 'prepare', 'update', 'fix', 'report'

You can customize these in the `.env` file.

## Contributing

Feel free to fork this repository and submit pull requests for improvements.