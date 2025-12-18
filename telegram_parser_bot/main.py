#!/usr/bin/env python3
"""
Telegram Bot for parsing chats, collecting reports and creating tasks for personnel.
"""

import asyncio
import logging
from datetime import datetime
import sqlite3
from typing import Dict, List, Optional
import json

from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
from telethon.tl.types import PeerUser, PeerChat, PeerChannel
from telethon.tl.types import MessageMediaPhoto
from telethon.tl.functions.messages import GetHistoryRequest

from config import get_config


class TelegramParserBot:
    def __init__(self):
        # Load configuration
        self.config = get_config()
        
        # Initialize client
        self.client = TelegramClient('session_name', self.config.api_id, self.config.api_hash)
        
        # Setup database
        self.db_path = self.config.db_path
        self.init_database()
        
        # Logger setup
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('bot.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def init_database(self):
        """Initialize SQLite database with tables for tasks and reports."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create tasks table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                assigned_to TEXT,
                status TEXT DEFAULT 'pending',
                priority TEXT DEFAULT 'medium',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                due_date TIMESTAMP
            )
        ''')
        
        # Create reports table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                message_id INTEGER,
                sender_id INTEGER,
                content TEXT,
                parsed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                keywords TEXT
            )
        ''')
        
        # Add photo_path column if it doesn't exist
        try:
            cursor.execute("ALTER TABLE reports ADD COLUMN photo_path TEXT")
            # Use print instead of logger since logger might not be initialized yet
            print("Added photo_path column to reports table")
        except sqlite3.OperationalError:
            # Column already exists
            pass
        
        # Create photos table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id INTEGER,
                chat_id INTEGER,
                file_path TEXT NOT NULL,
                file_size INTEGER,
                date_downloaded TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()

    async def start_client(self):
        """Start the Telegram client and authenticate."""
        await self.client.start()
        
        if not await self.client.is_user_authorized():
            await self.client.send_code_request(self.config.phone_number)
            try:
                await self.client.sign_in(self.config.phone_number, input('Enter the code: '))
            except SessionPasswordNeededError:
                password = input('Enter your password: ')
                await self.client.sign_in(password=password)

    async def parse_chat(self, chat_identifier: str, limit: int = 100):
        """
        Parse messages from a specific chat/channel.
        
        Args:
            chat_identifier: Chat username, ID, or invite link
            limit: Number of messages to fetch
        """
        try:
            entity = await self.client.get_entity(chat_identifier)
            
            # Fetch messages
            messages = await self.client(GetHistoryRequest(
                peer=entity,
                limit=limit,
                offset_date=None,
                offset_id=0,
                max_id=0,
                min_id=0,
                add_offset=0,
                hash=0
            ))
            
            parsed_messages = []
            for message in messages.messages:
                # Process text content if available
                text_content = message.message if message.message else ""
                
                # Check for media (photos)
                photo_path = None
                if message.media and isinstance(message.media, MessageMediaPhoto):
                    photo_path = await self.download_photo(message, entity.id)
                
                # Only create a record if there's text content or a photo
                if text_content or photo_path:
                    parsed_msg = {
                        'id': message.id,
                        'date': message.date,
                        'sender_id': message.from_id.user_id if message.from_id else None,
                        'text': text_content,
                        'chat_id': entity.id,
                        'photo_path': photo_path
                    }
                    
                    # Check for keywords that might indicate tasks
                    task_keywords = self.find_task_keywords(text_content)
                    if task_keywords:
                        # Create a task from the message
                        await self.create_task_from_message(parsed_msg, task_keywords)
                    
                    # Save the message to reports
                    await self.save_report_with_photo(parsed_msg, task_keywords, photo_path)
                    parsed_messages.append(parsed_msg)
                    
                    if text_content:
                        self.logger.info(f"Parsed message {message.id} from {parsed_msg['date']}")
                    if photo_path:
                        self.logger.info(f"Downloaded photo for message {message.id} to {photo_path}")
            
            return parsed_messages
            
        except Exception as e:
            self.logger.error(f"Error parsing chat {chat_identifier}: {e}")
            return []

    def find_task_keywords(self, text: str) -> List[str]:
        """
        Find keywords in text that indicate tasks need to be created.
        
        Args:
            text: Message text to analyze
            
        Returns:
            List of keywords found
        """
        # Use keywords from config
        task_keywords = self.config.task_keywords
        
        text_lower = text.lower()
        found_keywords = []
        
        for keyword in task_keywords:
            if keyword.lower() in text_lower:
                found_keywords.append(keyword)
                
        return found_keywords

    async def create_task_from_message(self, message_data: Dict, keywords: List[str]):
        """
        Create a task based on parsed message data.
        
        Args:
            message_data: Parsed message information
            keywords: Keywords found in the message
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Extract task information from message
            title = f"Task from {message_data['date'].strftime('%Y-%m-%d %H:%M')}"
            description = f"Message: {message_data['text'][:200]}...\nFrom chat: {message_data['chat_id']}\nKeywords: {', '.join(keywords)}"
            
            cursor.execute('''
                INSERT INTO tasks (title, description, status, priority)
                VALUES (?, ?, ?, ?)
            ''', (title, description, 'pending', 'medium'))
            
            task_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            self.logger.info(f"Created task {task_id} from message {message_data['id']}")
            
        except Exception as e:
            self.logger.error(f"Error creating task from message: {e}")

    async def download_photo(self, message, chat_id: int):
        """
        Download photo from message to local storage.
        
        Args:
            message: Telegram message object containing photo
            chat_id: ID of the chat where the photo was sent
            
        Returns:
            Path to downloaded photo file or None if failed
        """
        try:
            # Create a unique filename using message ID and timestamp
            photo_filename = f"photo_{chat_id}_{message.id}_{int(message.date.timestamp())}.jpg"
            photo_path = os.path.join("photos", photo_filename)
            
            # Make sure the photos directory exists
            os.makedirs("photos", exist_ok=True)
            
            # Download the photo
            await self.client.download_media(message, file=photo_path)
            
            # Store photo info in the database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get file size
            file_size = os.path.getsize(photo_path) if os.path.exists(photo_path) else 0
            
            cursor.execute('''
                INSERT INTO photos (message_id, chat_id, file_path, file_size)
                VALUES (?, ?, ?, ?)
            ''', (message.id, chat_id, photo_path, file_size))
            
            conn.commit()
            conn.close()
            
            return photo_path
            
        except Exception as e:
            self.logger.error(f"Error downloading photo from message {message.id}: {e}")
            return None

    async def save_report_with_photo(self, message_data: Dict, keywords: List[str], photo_path: str = None):
        """
        Save parsed message to reports table, including photo path if available.
        
        Args:
            message_data: Parsed message information
            keywords: Keywords found in the message
            photo_path: Path to downloaded photo file
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO reports (chat_id, message_id, sender_id, content, keywords, photo_path)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                message_data['chat_id'],
                message_data['id'],
                message_data['sender_id'],
                message_data['text'],
                ', '.join(keywords) if keywords else None,
                photo_path
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            self.logger.error(f"Error saving report: {e}")

    async def save_report(self, message_data: Dict, keywords: List[str]):
        """
        Save parsed message to reports table (legacy method).
        
        Args:
            message_data: Parsed message information
            keywords: Keywords found in the message
        """
        await self.save_report_with_photo(message_data, keywords, None)

    async def get_tasks(self, status: str = None) -> List[Dict]:
        """
        Retrieve tasks from database.
        
        Args:
            status: Filter by status ('pending', 'in_progress', 'completed', etc.)
            
        Returns:
            List of tasks
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if status:
                cursor.execute('SELECT * FROM tasks WHERE status = ? ORDER BY created_at DESC', (status,))
            else:
                cursor.execute('SELECT * FROM tasks ORDER BY created_at DESC')
            
            rows = cursor.fetchall()
            columns = [description[0] for description in cursor.description]
            
            tasks = []
            for row in rows:
                task = dict(zip(columns, row))
                tasks.append(task)
            
            conn.close()
            return tasks
            
        except Exception as e:
            self.logger.error(f"Error retrieving tasks: {e}")
            return []

    async def update_task_status(self, task_id: int, status: str):
        """
        Update task status.
        
        Args:
            task_id: Task ID to update
            status: New status
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE tasks 
                SET status = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE id = ?
            ''', (status, task_id))
            
            conn.commit()
            conn.close()
            
            self.logger.info(f"Updated task {task_id} status to {status}")
            
        except Exception as e:
            self.logger.error(f"Error updating task status: {e}")

    async def run_parsing_cycle(self, chat_identifiers: List[str] = None, interval_minutes: int = None):
        """
        Run continuous parsing cycle.
        
        Args:
            chat_identifiers: List of chats/channels to parse (uses config if None)
            interval_minutes: Time interval between parsing cycles (uses config if None)
        """
        if chat_identifiers is None:
            chat_identifiers = self.config.chats_to_monitor
        if interval_minutes is None:
            interval_minutes = self.config.parsing_interval_minutes
            
        self.logger.info(f"Starting parsing cycle for chats: {chat_identifiers}")
        self.logger.info(f"Parsing interval: {interval_minutes} minutes")
        
        while True:
            for chat_id in chat_identifiers:
                self.logger.info(f"Parsing chat: {chat_id}")
                await self.parse_chat(chat_id, limit=self.config.message_limit)
            
            self.logger.info(f"Waiting {interval_minutes} minutes before next cycle...")
            await asyncio.sleep(interval_minutes * 60)


def main():
    """Main function to run the bot."""
    bot = TelegramParserBot()
    
    try:
        with bot.client:
            bot.client.loop.run_until_complete(bot.run_parsing_cycle())
    except KeyboardInterrupt:
        print("Bot stopped by user.")
    except Exception as e:
        print(f"Error running bot: {e}")


if __name__ == "__main__":
    main()