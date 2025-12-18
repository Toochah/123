#!/usr/bin/env python3
"""
Utility functions for the Telegram Parser Bot.
"""

import sqlite3
from typing import List, Dict
import json
from datetime import datetime


class TaskManager:
    """Utility class to manage tasks and reports."""
    
    def __init__(self, db_path: str = 'tasks.db'):
        self.db_path = db_path

    def get_all_tasks(self) -> List[Dict]:
        """Retrieve all tasks from the database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM tasks ORDER BY created_at DESC')
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        tasks = []
        for row in rows:
            task = dict(zip(columns, row))
            tasks.append(task)
        
        conn.close()
        return tasks

    def get_tasks_by_status(self, status: str) -> List[Dict]:
        """Retrieve tasks filtered by status."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM tasks WHERE status = ? ORDER BY created_at DESC', (status,))
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        tasks = []
        for row in rows:
            task = dict(zip(columns, row))
            tasks.append(task)
        
        conn.close()
        return tasks

    def get_recent_reports(self, limit: int = 10) -> List[Dict]:
        """Retrieve recent reports from the database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM reports ORDER BY parsed_at DESC LIMIT ?', (limit,))
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        reports = []
        for row in rows:
            report = dict(zip(columns, row))
            reports.append(report)
        
        conn.close()
        return reports

    def get_reports_with_photos(self, limit: int = 10) -> List[Dict]:
        """Retrieve recent reports that contain photos."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM reports WHERE photo_path IS NOT NULL ORDER BY parsed_at DESC LIMIT ?', (limit,))
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        reports = []
        for row in rows:
            report = dict(zip(columns, row))
            reports.append(report)
        
        conn.close()
        return reports

    def get_photos_info(self, limit: int = 10) -> List[Dict]:
        """Retrieve information about downloaded photos."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM photos ORDER BY date_downloaded DESC LIMIT ?', (limit,))
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        
        photos = []
        for row in rows:
            photo = dict(zip(columns, row))
            photos.append(photo)
        
        conn.close()
        return photos

    def generate_daily_report(self, date: str = None) -> Dict:
        """Generate a daily report with statistics."""
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Count tasks by status
        cursor.execute('SELECT status, COUNT(*) FROM tasks WHERE DATE(created_at) = ? GROUP BY status', (date,))
        status_counts = dict(cursor.fetchall())
        
        # Count reports for the day
        cursor.execute('SELECT COUNT(*) FROM reports WHERE DATE(parsed_at) = ?', (date,))
        report_count = cursor.fetchone()[0]
        
        # Get new tasks for the day
        cursor.execute('SELECT * FROM tasks WHERE DATE(created_at) = ? ORDER BY created_at DESC', (date,))
        new_tasks = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        new_tasks_list = []
        for row in new_tasks:
            task = dict(zip(columns, row))
            new_tasks_list.append(task)
        
        conn.close()
        
        report = {
            'date': date,
            'total_reports_parsed': report_count,
            'tasks_created': len(new_tasks_list),
            'task_status_breakdown': status_counts,
            'new_tasks': new_tasks_list
        }
        
        return report

    def export_tasks_to_json(self, filename: str = 'tasks_export.json'):
        """Export all tasks to a JSON file."""
        tasks = self.get_all_tasks()
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(tasks, f, ensure_ascii=False, indent=2, default=str)
        
        return f"Tasks exported to {filename}"

    def export_reports_to_json(self, filename: str = 'reports_export.json'):
        """Export all reports to a JSON file."""
        reports = self.get_recent_reports(limit=1000)  # Get last 1000 reports
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(reports, f, ensure_ascii=False, indent=2, default=str)
        
        return f"Reports exported to {filename}"


def print_tasks_summary():
    """Print a summary of tasks to console."""
    tm = TaskManager()
    
    print("=== TASK SUMMARY ===")
    
    all_tasks = tm.get_all_tasks()
    print(f"Total tasks: {len(all_tasks)}")
    
    pending_tasks = tm.get_tasks_by_status('pending')
    print(f"Pending tasks: {len(pending_tasks)}")
    
    in_progress_tasks = tm.get_tasks_by_status('in_progress')
    print(f"In-progress tasks: {len(in_progress_tasks)}")
    
    completed_tasks = tm.get_tasks_by_status('completed')
    print(f"Completed tasks: {len(completed_tasks)}")
    
    print("\n=== RECENT REPORTS ===")
    recent_reports = tm.get_recent_reports(5)
    for i, report in enumerate(recent_reports, 1):
        print(f"{i}. Chat ID: {report['chat_id']}, Message ID: {report['message_id']}")
        print(f"   Content preview: {report['content'][:100]}...")
        print(f"   Keywords: {report['keywords']}")
        if report.get('photo_path'):
            print(f"   Photo: {report['photo_path']}")
        print()

    print("\n=== RECENT REPORTS WITH PHOTOS ===")
    reports_with_photos = tm.get_reports_with_photos(5)
    for i, report in enumerate(reports_with_photos, 1):
        print(f"{i}. Chat ID: {report['chat_id']}, Message ID: {report['message_id']}")
        print(f"   Content preview: {report['content'][:100]}...")
        print(f"   Photo: {report['photo_path']}")
        print()

    print("\n=== RECENT PHOTOS ===")
    photos = tm.get_photos_info(5)
    for i, photo in enumerate(photos, 1):
        print(f"{i}. Message ID: {photo['message_id']}, Chat ID: {photo['chat_id']}")
        print(f"   File: {photo['file_path']}")
        print(f"   Size: {photo['file_size']} bytes")
        print(f"   Downloaded: {photo['date_downloaded']}")
        print()


if __name__ == "__main__":
    print_tasks_summary()