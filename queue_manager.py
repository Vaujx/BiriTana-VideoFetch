"""
Queue Manager for Video Downloads
Handles queue persistence and management
"""

import json
import threading
import time
from pathlib import Path
from datetime import datetime
from collections import deque
from enum import Enum

class DownloadStatus(Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    COMPLETED = "completed"
    FAILED = "failed"

class QueueItem:
    """Represents a single queue item"""
    
    def __init__(self, url, status=DownloadStatus.PENDING):
        self.url = url
        self.status = status
        self.added_time = datetime.now().isoformat()
        self.completed_time = None
        self.error_message = None
        self.retry_count = 0
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'url': self.url,
            'status': self.status.value,
            'added_time': self.added_time,
            'completed_time': self.completed_time,
            'error_message': self.error_message,
            'retry_count': self.retry_count
        }
    
    @classmethod
    def from_dict(cls, data):
        """Create QueueItem from dictionary"""
        item = cls(data['url'], DownloadStatus(data['status']))
        item.added_time = data.get('added_time')
        item.completed_time = data.get('completed_time')
        item.error_message = data.get('error_message')
        item.retry_count = data.get('retry_count', 0)
        return item

class QueueManager:
    """Manages the download queue with persistence"""
    
    def __init__(self, queue_file="download_queue.json"):
        self.queue_file = Path(queue_file)
        self.queue = deque()
        self.queue_dict = {}  # URL -> QueueItem mapping for fast lookup
        self.lock = threading.Lock()
        
        # Load existing queue
        self.load_queue()
    
    def add_url(self, url):
        """Add URL to the queue"""
        with self.lock:
            # Check if URL already exists
            if url in self.queue_dict:
                existing_item = self.queue_dict[url]
                # Only re-add if it failed before
                if existing_item.status == DownloadStatus.FAILED:
                    existing_item.status = DownloadStatus.PENDING
                    existing_item.retry_count += 1
                    existing_item.error_message = None
                    self.queue.append(existing_item)
                return existing_item.status != DownloadStatus.PENDING
            
            # Add new item
            item = QueueItem(url)
            self.queue.append(item)
            self.queue_dict[url] = item
            
            # Save queue
            self.save_queue()
            return True
    
    def get_next_url(self):
        """Get next URL from queue for downloading"""
        with self.lock:
            while self.queue:
                item = self.queue.popleft()
                if item.status == DownloadStatus.PENDING:
                    return item.url
            return None
    
    def mark_downloading(self, url):
        """Mark URL as currently downloading"""
        with self.lock:
            if url in self.queue_dict:
                self.queue_dict[url].status = DownloadStatus.DOWNLOADING
                self.save_queue()
    
    def mark_completed(self, url):
        """Mark URL as completed"""
        with self.lock:
            if url in self.queue_dict:
                item = self.queue_dict[url]
                item.status = DownloadStatus.COMPLETED
                item.completed_time = datetime.now().isoformat()
                self.save_queue()
    
    def mark_failed(self, url, error_message):
        """Mark URL as failed"""
        with self.lock:
            if url in self.queue_dict:
                item = self.queue_dict[url]
                item.status = DownloadStatus.FAILED
                item.error_message = error_message
                item.completed_time = datetime.now().isoformat()
                self.save_queue()
    
    def clear_queue(self):
        """Clear the entire queue"""
        with self.lock:
            self.queue.clear()
            self.queue_dict.clear()
            self.save_queue()
    
    def get_queue_stats(self):
        """Get queue statistics"""
        with self.lock:
            stats = {
                'pending': 0,
                'downloading': 0,
                'completed': 0,
                'failed': 0,
                'total': len(self.queue_dict)
            }
            
            for item in self.queue_dict.values():
                stats[item.status.value] += 1
            
            # Add items still in queue as pending
            stats['pending'] = len(self.queue)
            
            return stats
    
    def display_queue_status(self):
        """Display current queue status"""
        stats = self.get_queue_stats()
        
        print("\n📋 Queue Status:")
        print("=" * 40)
        print(f"📝 Pending:     {stats['pending']}")
        print(f"⬇️  Downloading: {stats['downloading']}")
        print(f"✅ Completed:   {stats['completed']}")
        print(f"❌ Failed:      {stats['failed']}")
        print(f"📊 Total:       {stats['total']}")
        print("=" * 40)
        
        # Show recent items
        if stats['total'] > 0:
            print("\n🔍 Recent Items:")
            with self.lock:
                recent_items = list(self.queue_dict.values())[-10:]  # Last 10 items
                
                for item in recent_items:
                    status_icon = {
                        DownloadStatus.PENDING: "⏳",
                        DownloadStatus.DOWNLOADING: "⬇️",
                        DownloadStatus.COMPLETED: "✅",
                        DownloadStatus.FAILED: "❌"
                    }.get(item.status, "❓")
                    
                    url_short = item.url[:60] + "..." if len(item.url) > 60 else item.url
                    print(f"  {status_icon} {url_short}")
                    
                    if item.error_message:
                        print(f"     Error: {item.error_message}")
    
    def save_queue(self):
        """Save queue to file"""
        try:
            queue_data = {
                'items': [item.to_dict() for item in self.queue_dict.values()],
                'pending_urls': [item.url for item in self.queue if item.status == DownloadStatus.PENDING]
            }
            
            with open(self.queue_file, 'w') as f:
                json.dump(queue_data, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save queue: {e}")
    
    def load_queue(self):
        """Load queue from file"""
        if not self.queue_file.exists():
            return
        
        try:
            with open(self.queue_file, 'r') as f:
                queue_data = json.load(f)
            
            # Load all items
            for item_data in queue_data.get('items', []):
                item = QueueItem.from_dict(item_data)
                self.queue_dict[item.url] = item
            
            # Rebuild pending queue
            pending_urls = queue_data.get('pending_urls', [])
            for url in pending_urls:
                if url in self.queue_dict:
                    item = self.queue_dict[url]
                    if item.status == DownloadStatus.PENDING:
                        self.queue.append(item)
            
            print(f"📂 Loaded {len(self.queue_dict)} items from queue")
            
        except Exception as e:
            print(f"Warning: Failed to load queue: {e}")
            # Create empty queue on error
            self.queue.clear()
            self.queue_dict.clear()
