#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Time Manager for the Multi-Chamber Test application.

This module provides a robust TimeManager class for managing system time
and Real-Time Clock (RTC) synchronization with multiple fallback methods
and comprehensive error handling.
"""

import subprocess
import datetime
import logging
import platform
import re
from typing import Tuple, Dict, Optional, Any
from enum import Enum


class TimeSetMethod(Enum):
    """Enumeration of available time-setting methods."""
    TIMEDATECTL = "timedatectl"
    DATE_HWCLOCK = "date+hwclock"
    HWCLOCK_DIRECT = "hwclock"
    WINDOWS = "windows"
    UNKNOWN = "unknown"


class TimeManager:
    """
    Manager for system time and RTC operations.
    
    Provides a unified interface for setting system time and RTC across
    different platforms and configurations. Implements automatic fallback
    between different time-setting methods.
    
    Priority order:
    1. timedatectl (modern systemd-based systems)
    2. date + hwclock (legacy Linux)
    3. hwclock direct (emergency fallback)
    4. Windows commands (Windows platform)
    """
    
    def __init__(self):
        """Initialize the TimeManager."""
        self.logger = logging.getLogger('TimeManager')
        self._setup_logger()
        
        # Detect system capabilities
        self.platform = platform.system().lower()
        self.available_methods = self._detect_available_methods()
        self.preferred_method = self._select_preferred_method()
        
        self.logger.info(f"TimeManager initialized on {self.platform}")
        self.logger.info(f"Available methods: {[m.value for m in self.available_methods]}")
        self.logger.info(f"Preferred method: {self.preferred_method.value}")
    
    def _setup_logger(self):
        """Configure logging for the time manager."""
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    def _detect_available_methods(self) -> list:
        """
        Detect which time-setting methods are available on this system.
        
        Returns:
            List of TimeSetMethod enums for available methods
        """
        available = []
        
        if self.platform in ['linux', 'darwin']:
            # Check for timedatectl
            if self._command_exists('timedatectl'):
                available.append(TimeSetMethod.TIMEDATECTL)
                self.logger.debug("timedatectl is available")
            
            # Check for date command
            if self._command_exists('date'):
                # Check for hwclock
                if self._command_exists('hwclock'):
                    available.append(TimeSetMethod.DATE_HWCLOCK)
                    available.append(TimeSetMethod.HWCLOCK_DIRECT)
                    self.logger.debug("date and hwclock are available")
        
        elif self.platform == 'windows':
            available.append(TimeSetMethod.WINDOWS)
            self.logger.debug("Windows time commands available")
        
        if not available:
            available.append(TimeSetMethod.UNKNOWN)
            self.logger.warning("No known time-setting methods detected")
        
        return available
    
    def _command_exists(self, command: str) -> bool:
        """
        Check if a command exists on the system.
        
        Args:
            command: Command name to check
            
        Returns:
            True if command exists and is executable
        """
        try:
            result = subprocess.run(
                ['which', command],
                capture_output=True,
                timeout=2
            )
            return result.returncode == 0
        except Exception:
            return False
    
    def _select_preferred_method(self) -> TimeSetMethod:
        """
        Select the preferred time-setting method based on availability.
        
        Returns:
            TimeSetMethod enum for preferred method
        """
        # Priority order
        priority = [
            TimeSetMethod.TIMEDATECTL,
            TimeSetMethod.DATE_HWCLOCK,
            TimeSetMethod.HWCLOCK_DIRECT,
            TimeSetMethod.WINDOWS
        ]
        
        for method in priority:
            if method in self.available_methods:
                return method
        
        return TimeSetMethod.UNKNOWN
    
    def set_time(
        self,
        year: int,
        month: int,
        day: int,
        hour: int,
        minute: int,
        second: int = 0
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Set system time and RTC with automatic method selection and fallback.
        
        Args:
            year: Year (2000-2100)
            month: Month (1-12)
            day: Day (1-31)
            hour: Hour (0-23)
            minute: Minute (0-59)
            second: Second (0-59), defaults to 0
            
        Returns:
            Tuple of (success, message, details)
            - success: bool indicating if time was set successfully
            - message: Human-readable status message
            - details: Dict with detailed information about the operation
        """
        # Validate input
        is_valid, error_msg = self.validate_datetime(
            year, month, day, hour, minute, second
        )
        if not is_valid:
            return False, error_msg, {'error': 'validation_failed'}
        
        # Get current time before changing
        old_time = datetime.datetime.now()
        
        # Try preferred method first
        success, message, details = self._try_set_time_with_method(
            self.preferred_method,
            year, month, day, hour, minute, second
        )
        
        if success:
            # Log the change
            self._log_time_change(
                old_time,
                datetime.datetime(year, month, day, hour, minute, second),
                self.preferred_method,
                True
            )
            return True, message, details
        
        # Try fallback methods
        self.logger.warning(
            f"Preferred method {self.preferred_method.value} failed, trying fallbacks"
        )
        
        for method in self.available_methods:
            if method == self.preferred_method:
                continue  # Already tried
            
            self.logger.info(f"Attempting fallback method: {method.value}")
            success, message, details = self._try_set_time_with_method(
                method,
                year, month, day, hour, minute, second
            )
            
            if success:
                self._log_time_change(
                    old_time,
                    datetime.datetime(year, month, day, hour, minute, second),
                    method,
                    True
                )
                details['used_fallback'] = True
                details['fallback_method'] = method.value
                return True, message, details
        
        # All methods failed
        self._log_time_change(
            old_time,
            datetime.datetime(year, month, day, hour, minute, second),
            TimeSetMethod.UNKNOWN,
            False
        )
        
        return False, "All time-setting methods failed", {
            'error': 'all_methods_failed',
            'attempted_methods': [m.value for m in self.available_methods]
        }
    
    def _try_set_time_with_method(
        self,
        method: TimeSetMethod,
        year: int,
        month: int,
        day: int,
        hour: int,
        minute: int,
        second: int
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Attempt to set time using a specific method.
        
        Args:
            method: TimeSetMethod to use
            year, month, day, hour, minute, second: Time components
            
        Returns:
            Tuple of (success, message, details)
        """
        try:
            if method == TimeSetMethod.TIMEDATECTL:
                return self._set_time_timedatectl(
                    year, month, day, hour, minute, second
                )
            elif method == TimeSetMethod.DATE_HWCLOCK:
                return self._set_time_date_hwclock(
                    year, month, day, hour, minute, second
                )
            elif method == TimeSetMethod.HWCLOCK_DIRECT:
                return self._set_time_hwclock_direct(
                    year, month, day, hour, minute, second
                )
            elif method == TimeSetMethod.WINDOWS:
                return self._set_time_windows(
                    year, month, day, hour, minute, second
                )
            else:
                return False, f"Unsupported method: {method.value}", {
                    'error': 'unsupported_method'
                }
        except Exception as e:
            self.logger.error(f"Exception in {method.value}: {e}")
            return False, f"Error using {method.value}: {str(e)}", {
                'error': 'exception',
                'exception': str(e)
            }
    
    def _set_time_timedatectl(
        self,
        year: int,
        month: int,
        day: int,
        hour: int,
        minute: int,
        second: int
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Set time using timedatectl (automatically syncs RTC).
        
        Returns:
            Tuple of (success, message, details)
        """
        datetime_str = f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}"
        
        try:
            # Set time using timedatectl
            result = subprocess.run(
                ['sudo', '-n', 'timedatectl', 'set-time', datetime_str],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                error_msg = result.stderr.strip() if result.stderr else "Unknown error"
                self.logger.error(f"timedatectl failed: {error_msg}")
                return False, f"timedatectl error: {error_msg}", {
                    'method': 'timedatectl',
                    'returncode': result.returncode,
                    'stderr': error_msg
                }
            
            # Verify the time was set
            verify_success, verify_details = self._verify_time_set(
                year, month, day, hour, minute
            )
            
            if verify_success:
                return True, "System time and RTC updated successfully", {
                    'method': 'timedatectl',
                    'system_time_updated': True,
                    'rtc_updated': True,
                    'verified': True
                }
            else:
                return True, "Time set but verification inconclusive", {
                    'method': 'timedatectl',
                    'system_time_updated': True,
                    'rtc_updated': True,
                    'verified': False,
                    'verify_details': verify_details
                }
        
        except subprocess.TimeoutExpired:
            self.logger.error("timedatectl command timed out")
            return False, "Command timed out", {
                'method': 'timedatectl',
                'error': 'timeout'
            }
        except Exception as e:
            self.logger.error(f"Exception in timedatectl: {e}")
            return False, f"Exception: {str(e)}", {
                'method': 'timedatectl',
                'error': 'exception',
                'exception': str(e)
            }
    
    def _set_time_date_hwclock(
        self,
        year: int,
        month: int,
        day: int,
        hour: int,
        minute: int,
        second: int
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Set time using date command, then sync to RTC with hwclock.
        
        Returns:
            Tuple of (success, message, details)
        """
        datetime_str = f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}"
        
        try:
            # Step 1: Set system time
            result1 = subprocess.run(
                ['sudo', '-n', 'date', '-s', datetime_str],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result1.returncode != 0:
                error_msg = result1.stderr.strip() if result1.stderr else "Unknown error"
                self.logger.error(f"date command failed: {error_msg}")
                return False, f"Failed to set system time: {error_msg}", {
                    'method': 'date+hwclock',
                    'step': 'date',
                    'returncode': result1.returncode,
                    'stderr': error_msg
                }
            
            self.logger.info("System time set, syncing to RTC...")
            
            # Step 2: Sync system time to RTC
            result2 = subprocess.run(
                ['sudo', '-n', 'hwclock', '--systohc'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result2.returncode != 0:
                error_msg = result2.stderr.strip() if result2.stderr else "Unknown error"
                self.logger.error(f"hwclock sync failed: {error_msg}")
                return False, "System time set but RTC sync failed - will reset on reboot!", {
                    'method': 'date+hwclock',
                    'step': 'hwclock',
                    'system_time_updated': True,
                    'rtc_updated': False,
                    'returncode': result2.returncode,
                    'stderr': error_msg
                }
            
            # Verify RTC was updated
            rtc_time = self._get_rtc_time()
            if rtc_time:
                self.logger.info(f"RTC updated successfully: {rtc_time}")
            
            return True, "System time and RTC updated successfully", {
                'method': 'date+hwclock',
                'system_time_updated': True,
                'rtc_updated': True,
                'rtc_time': rtc_time
            }
        
        except subprocess.TimeoutExpired:
            self.logger.error("Command timed out")
            return False, "Command timed out", {
                'method': 'date+hwclock',
                'error': 'timeout'
            }
        except Exception as e:
            self.logger.error(f"Exception in date+hwclock: {e}")
            return False, f"Exception: {str(e)}", {
                'method': 'date+hwclock',
                'error': 'exception',
                'exception': str(e)
            }
    
    def _set_time_hwclock_direct(
        self,
        year: int,
        month: int,
        day: int,
        hour: int,
        minute: int,
        second: int
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Directly set RTC hardware clock, then sync to system.
        
        Returns:
            Tuple of (success, message, details)
        """
        datetime_str = f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}"
        
        try:
            # Step 1: Set RTC directly
            result1 = subprocess.run(
                ['sudo', '-n', 'hwclock', '--set', '--date', datetime_str],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result1.returncode != 0:
                error_msg = result1.stderr.strip() if result1.stderr else "Unknown error"
                self.logger.error(f"hwclock set failed: {error_msg}")
                return False, f"Failed to set RTC: {error_msg}", {
                    'method': 'hwclock',
                    'step': 'set',
                    'returncode': result1.returncode,
                    'stderr': error_msg
                }
            
            self.logger.info("RTC set, syncing to system clock...")
            
            # Step 2: Sync RTC to system clock
            result2 = subprocess.run(
                ['sudo', '-n', 'hwclock', '--hctosys'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result2.returncode != 0:
                error_msg = result2.stderr.strip() if result2.stderr else "Unknown error"
                self.logger.warning(f"hwclock to system sync failed: {error_msg}")
                # RTC is set but system clock not updated - unusual but not critical
                return True, "RTC set but system sync failed", {
                    'method': 'hwclock',
                    'rtc_updated': True,
                    'system_time_updated': False,
                    'warning': error_msg
                }
            
            return True, "RTC and system time updated successfully", {
                'method': 'hwclock',
                'rtc_updated': True,
                'system_time_updated': True
            }
        
        except subprocess.TimeoutExpired:
            self.logger.error("Command timed out")
            return False, "Command timed out", {
                'method': 'hwclock',
                'error': 'timeout'
            }
        except Exception as e:
            self.logger.error(f"Exception in hwclock: {e}")
            return False, f"Exception: {str(e)}", {
                'method': 'hwclock',
                'error': 'exception',
                'exception': str(e)
            }
    
    def _set_time_windows(
        self,
        year: int,
        month: int,
        day: int,
        hour: int,
        minute: int,
        second: int
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Set time on Windows systems.
        
        Returns:
            Tuple of (success, message, details)
        """
        try:
            # Windows needs separate date and time commands
            date_cmd = f"date {month:02d}-{day:02d}-{year:04d}"
            time_cmd = f"time {hour:02d}:{minute:02d}:{second:02d}"
            
            import os
            exit_code1 = os.system(date_cmd)
            exit_code2 = os.system(time_cmd)
            
            if exit_code1 == 0 and exit_code2 == 0:
                return True, "System time updated successfully", {
                    'method': 'windows',
                    'system_time_updated': True
                }
            else:
                return False, "Failed to set Windows time", {
                    'method': 'windows',
                    'date_exitcode': exit_code1,
                    'time_exitcode': exit_code2
                }
        
        except Exception as e:
            self.logger.error(f"Exception in Windows time setting: {e}")
            return False, f"Exception: {str(e)}", {
                'method': 'windows',
                'error': 'exception',
                'exception': str(e)
            }
    
    def _verify_time_set(
        self,
        year: int,
        month: int,
        day: int,
        hour: int,
        minute: int
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Verify that the time was actually set correctly.
        
        Args:
            year, month, day, hour, minute: Expected time components
            
        Returns:
            Tuple of (success, details)
        """
        try:
            # Check system time
            now = datetime.datetime.now()
            
            # Allow 2-minute tolerance for verification
            time_diff = abs(
                (now - datetime.datetime(year, month, day, hour, minute)).total_seconds()
            )
            
            if time_diff <= 120:  # Within 2 minutes
                return True, {
                    'system_time_correct': True,
                    'time_difference_seconds': time_diff
                }
            else:
                return False, {
                    'system_time_correct': False,
                    'time_difference_seconds': time_diff,
                    'expected': f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}",
                    'actual': now.strftime("%Y-%m-%d %H:%M")
                }
        
        except Exception as e:
            self.logger.error(f"Error verifying time: {e}")
            return False, {'error': str(e)}
    
    def _get_rtc_time(self) -> Optional[str]:
        """
        Get the current RTC time.
        
        Returns:
            RTC time string or None if unavailable
        """
        try:
            result = subprocess.run(
                ['sudo', '-n', 'hwclock', '--show'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                return None
        
        except Exception:
            return None
    
    def get_time_status(self) -> Dict[str, Any]:
        """
        Get comprehensive time status information.
        
        Returns:
            Dictionary with time status information
        """
        status = {
            'platform': self.platform,
            'available_methods': [m.value for m in self.available_methods],
            'preferred_method': self.preferred_method.value
        }
        
        # Get system time
        try:
            now = datetime.datetime.now()
            status['system_time'] = now.strftime("%Y-%m-%d %H:%M:%S")
            status['system_timezone'] = time.tzname
        except Exception as e:
            status['system_time_error'] = str(e)
        
        # Get RTC time (Linux only)
        if self.platform == 'linux':
            rtc_time = self._get_rtc_time()
            if rtc_time:
                status['rtc_time'] = rtc_time
            
            # Try to get timedatectl status
            try:
                result = subprocess.run(
                    ['timedatectl', 'status'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    status['timedatectl_output'] = result.stdout
                    # Parse key information
                    if 'synchronized: yes' in result.stdout.lower():
                        status['ntp_synchronized'] = True
                    elif 'synchronized: no' in result.stdout.lower():
                        status['ntp_synchronized'] = False
            except Exception:
                pass
        
        return status
    
    def validate_datetime(
        self,
        year: int,
        month: int,
        day: int,
        hour: int,
        minute: int,
        second: int
    ) -> Tuple[bool, str]:
        """
        Validate date and time components.
        
        Args:
            year, month, day, hour, minute, second: Time components to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate ranges
        if not 2000 <= year <= 2100:
            return False, f"Year must be between 2000 and 2100, got {year}"
        
        if not 1 <= month <= 12:
            return False, f"Month must be between 1 and 12, got {month}"
        
        if not 1 <= day <= 31:
            return False, f"Day must be between 1 and 31, got {day}"
        
        if not 0 <= hour <= 23:
            return False, f"Hour must be between 0 and 23, got {hour}"
        
        if not 0 <= minute <= 59:
            return False, f"Minute must be between 0 and 59, got {minute}"
        
        if not 0 <= second <= 59:
            return False, f"Second must be between 0 and 59, got {second}"
        
        # Validate the date is actually valid (e.g., not Feb 31)
        try:
            datetime.datetime(year, month, day, hour, minute, second)
        except ValueError as e:
            return False, f"Invalid date/time: {e}"
        
        return True, "Valid"
    
    def _log_time_change(
        self,
        old_time: datetime.datetime,
        new_time: datetime.datetime,
        method: TimeSetMethod,
        success: bool
    ):
        """
        Log a time change operation.
        
        Args:
            old_time: Previous time
            new_time: New time
            method: Method used
            success: Whether the operation succeeded
        """
        import os
        
        log_entry = {
            'timestamp': datetime.datetime.now().isoformat(),
            'old_time': old_time.strftime("%Y-%m-%d %H:%M:%S"),
            'new_time': new_time.strftime("%Y-%m-%d %H:%M:%S"),
            'method': method.value,
            'success': success,
            'user': os.getenv('USER', 'unknown'),
            'platform': self.platform
        }
        
        # Log to logger
        if success:
            self.logger.info(
                f"Time changed: {log_entry['old_time']} → {log_entry['new_time']} "
                f"(method: {method.value})"
            )
        else:
            self.logger.error(
                f"Time change failed: {log_entry['old_time']} → {log_entry['new_time']} "
                f"(method: {method.value})"
            )
        
        # Optionally log to file (create directory if needed)
        try:
            import json
            log_dir = '/var/log/multi-chamber'
            if not os.path.exists(log_dir):
                # Try to create, but don't fail if we can't
                try:
                    os.makedirs(log_dir, exist_ok=True)
                except OSError:
                    return  # Can't create log directory
            
            log_file = os.path.join(log_dir, 'time-changes.log')
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            # Log to logger but don't fail
            self.logger.debug(f"Could not write to time change log file: {e}")


# Module-level convenience functions
_time_manager_instance = None


def get_time_manager() -> TimeManager:
    """
    Get or create the singleton TimeManager instance.
    
    Returns:
        TimeManager instance
    """
    global _time_manager_instance
    if _time_manager_instance is None:
        _time_manager_instance = TimeManager()
    return _time_manager_instance


def set_system_time(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    second: int = 0
) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Convenience function to set system time and RTC.
    
    Args:
        year, month, day, hour, minute, second: Time components
        
    Returns:
        Tuple of (success, message, details)
    """
    manager = get_time_manager()
    return manager.set_time(year, month, day, hour, minute, second)


def get_time_status() -> Dict[str, Any]:
    """
    Convenience function to get time status.
    
    Returns:
        Dictionary with time status information
    """
    manager = get_time_manager()
    return manager.get_time_status()


if __name__ == '__main__':
    # Test/demonstration code
    import time as time_module
    
    manager = TimeManager()
    
    print("\n=== Time Manager Status ===")
    status = manager.get_time_status()
    for key, value in status.items():
        if key != 'timedatectl_output':  # Skip verbose output
            print(f"{key}: {value}")
    
    print("\n=== Testing Validation ===")
    # Test valid date
    valid, msg = manager.validate_datetime(2025, 10, 31, 10, 30, 0)
    print(f"2025-10-31 10:30:00: {valid} - {msg}")
    
    # Test invalid date
    valid, msg = manager.validate_datetime(2025, 2, 31, 10, 30, 0)
    print(f"2025-02-31 10:30:00: {valid} - {msg}")
    
    print("\n=== Available Methods ===")
    for method in manager.available_methods:
        print(f"- {method.value}")
    print(f"\nPreferred: {manager.preferred_method.value}")

