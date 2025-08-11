"""
Settings Manager for Video Downloader
Handles application configuration and persistence
"""

import json
import os
from pathlib import Path

class SettingsManager:
    """Manages application settings with persistence"""
    
    def __init__(self, config_file="config.json"):
        self.config_file = Path(config_file)
        
        # Default settings
        self.default_settings = {
            "output_directory": str(Path.home() / "Downloads" / "videos"),
            "quality_preference": "high",
            "worker_count": 4,
            "max_retries": 3,
            "concurrent_downloads": True,
            "resume_downloads": True
        }
        
        # Load existing settings or create defaults
        self.settings = self.load_settings()
    
    def load_settings(self):
        """Load settings from config file"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    loaded_settings = json.load(f)
                
                # Merge with defaults to ensure all keys exist
                settings = self.default_settings.copy()
                settings.update(loaded_settings)
                return settings
                
            except Exception as e:
                print(f"Warning: Failed to load settings: {e}")
                print("Using default settings...")
        
        return self.default_settings.copy()
    
    def save_settings(self):
        """Save current settings to config file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save settings: {e}")
    
    def get_output_directory(self):
        """Get the configured output directory"""
        output_dir = self.settings["output_directory"]
        
        # Expand user home directory
        if output_dir.startswith("~"):
            output_dir = str(Path(output_dir).expanduser())
        
        # Create directory if it doesn't exist
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        return output_dir
    
    def set_output_directory(self, directory):
        """Set the output directory"""
        # Expand user home directory
        if directory.startswith("~"):
            directory = str(Path(directory).expanduser())
        
        # Validate directory can be created
        try:
            Path(directory).mkdir(parents=True, exist_ok=True)
            self.settings["output_directory"] = directory
            self.save_settings()
            return True
        except Exception as e:
            print(f"Error: Cannot set output directory to {directory}: {e}")
            return False
    
    def get_quality_preference(self):
        """Get the video quality preference"""
        return self.settings["quality_preference"]
    
    def set_quality_preference(self, quality):
        """Set the video quality preference"""
        if quality in ["high", "half", "worst"]:
            self.settings["quality_preference"] = quality
            self.save_settings()
            return True
        return False
    
    def get_worker_count(self):
        """Get the number of download workers"""
        return self.settings["worker_count"]
    
    def set_worker_count(self, count):
        """Set the number of download workers"""
        if isinstance(count, int) and count > 0:
            self.settings["worker_count"] = count
            self.save_settings()
            return True
        return False
    
    def get_max_retries(self):
        """Get the maximum number of retries for failed downloads"""
        return self.settings["max_retries"]
    
    def set_max_retries(self, retries):
        """Set the maximum number of retries"""
        if isinstance(retries, int) and retries >= 0:
            self.settings["max_retries"] = retries
            self.save_settings()
            return True
        return False
    
    def is_concurrent_downloads_enabled(self):
        """Check if concurrent downloads are enabled"""
        return self.settings["concurrent_downloads"]
    
    def set_concurrent_downloads(self, enabled):
        """Enable or disable concurrent downloads"""
        self.settings["concurrent_downloads"] = bool(enabled)
        self.save_settings()
    
    def is_resume_downloads_enabled(self):
        """Check if download resuming is enabled"""
        return self.settings["resume_downloads"]
    
    def set_resume_downloads(self, enabled):
        """Enable or disable download resuming"""
        self.settings["resume_downloads"] = bool(enabled)
        self.save_settings()
    
    def get_all_settings(self):
        """Get all current settings"""
        return self.settings.copy()
    
    def reset_to_defaults(self):
        """Reset all settings to defaults"""
        self.settings = self.default_settings.copy()
        self.save_settings()
        print("Settings reset to defaults")
    
    def export_settings(self, file_path):
        """Export settings to a file"""
        try:
            with open(file_path, 'w') as f:
                json.dump(self.settings, f, indent=2)
            return True
        except Exception as e:
            print(f"Error exporting settings: {e}")
            return False
    
    def import_settings(self, file_path):
        """Import settings from a file"""
        try:
            with open(file_path, 'r') as f:
                imported_settings = json.load(f)
            
            # Validate imported settings
            valid_settings = {}
            for key, value in imported_settings.items():
                if key in self.default_settings:
                    valid_settings[key] = value
            
            # Update current settings
            self.settings.update(valid_settings)
            self.save_settings()
            return True
            
        except Exception as e:
            print(f"Error importing settings: {e}")
            return False
