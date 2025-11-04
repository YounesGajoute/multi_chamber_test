#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Quality Override System Module

Manages authorized quality personnel overrides when validation errors occur.
Enforces re-authentication, monitors override frequency, and maintains audit trail.

Author: Younes Gajoute (Techma)
Date: October 2025
"""

import logging
import time
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime, timedelta

from multi_chamber_test.database.counter_db import CounterDatabase


class OverrideReason:
    """Predefined override reasons for quality control"""
    REWORK = "Rework - Part returned for retest"
    PRODUCTION_ISSUE = "Production Issue - Out of sequence manufacturing"
    SYSTEM_ERROR = "System Error - Counter system malfunction"
    SPECIAL_APPROVAL = "Special Approval - Management authorized"
    CUSTOM = "Other - See comments"


class OverrideAlert:
    """Alert thresholds for override monitoring"""
    MAX_PER_HOUR = 5
    MAX_PER_DAY = 20
    MAX_PER_WEEK = 50
    ALERT_THRESHOLD_HOUR = 4  # Alert at 4 (before hitting limit of 5)
    ALERT_THRESHOLD_DAY = 15   # Alert at 15 (before hitting limit of 20)


class QualityOverrideSystem:
    """
    Manages quality personnel overrides for counter validation errors.
    
    Features:
    - Re-authentication required for EVERY override (high security)
    - Override frequency monitoring per user
    - Automatic alerts when thresholds exceeded
    - Complete audit trail of all overrides
    - Integration with RoleManager for permission checking
    
    Requirements Confirmed:
    - Password required for every single override (no sessions)
    - Operators cannot override (must contact quality)
    - Quality can skip sequence errors only
    - Format and duplicate errors cannot be overridden
    """
    
    def __init__(self, db_path: str = "data/counter.db"):
        """
        Initialize the Quality Override System.
        
        Args:
            db_path: Path to counter database
        """
        self.logger = logging.getLogger('QualityOverrideSystem')
        self.db = CounterDatabase(db_path)
        
        # Load role manager for permission checking
        try:
            from multi_chamber_test.core.roles import RoleManager
            self.role_manager = RoleManager()
        except Exception as e:
            self.logger.error(f"Error loading RoleManager: {e}")
            self.role_manager = None
        
        self.logger.info("Quality Override System initialized")
    
    # ==================== PERMISSION CHECKING ====================
    
    def check_override_permission(self, username: str) -> bool:
        """
        Check if user has permission to override counter errors.
        
        Args:
            username: Username to check
            
        Returns:
            True if user has override permission
        """
        if not self.role_manager:
            self.logger.warning("RoleManager not available - cannot check permissions")
            return False
        
        try:
            # Get user's role
            user_data = self.role_manager.get_user(username)
            if not user_data:
                self.logger.warning(f"User not found: {username}")
                return False
            
            role = user_data.get('role', 'OPERATOR')
            
            # Check if user has counter_override permission
            has_permission = self.role_manager.check_permission(username, 'counter_override')
            
            if not has_permission:
                self.logger.warning(f"User {username} ({role}) does not have override permission")
            
            return has_permission
            
        except Exception as e:
            self.logger.error(f"Error checking override permission: {e}")
            return False
    
    def authenticate_for_override(self, username: str, password: str) -> Tuple[bool, str]:
        """
        Authenticate user for override action.
        
        This enforces re-authentication - even if user is logged in,
        they must enter password again for security.
        
        Args:
            username: Username (can be typed or from barcode)
            password: Password (can be typed or from barcode)
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.role_manager:
            return (False, "Authentication system unavailable")
        
        try:
            # Step 1: Authenticate credentials
            user_id = self.role_manager.authenticate(username, password)
            if not user_id:
                self.logger.warning(f"Authentication failed for override attempt: {username}")
                return (False, "Invalid username or password")
            
            # Step 2: Check override permission
            if not self.check_override_permission(username):
                self.logger.warning(f"User {username} authenticated but lacks override permission")
                return (False, "User does not have override permission.\nContact administrator.")
            
            # Step 3: Check override frequency limits
            alert_msg = self.check_override_limits(user_id, username)
            if alert_msg:
                self.logger.warning(f"Override limit warning for {username}: {alert_msg}")
                # Don't block, just log - admin will be notified
            
            self.logger.info(f"Override authentication successful: {username}")
            return (True, "Authentication successful")
            
        except Exception as e:
            self.logger.error(f"Error during override authentication: {e}")
            return (False, f"Authentication error: {str(e)}")
    
    # ==================== OVERRIDE FREQUENCY MONITORING ====================
    
    def get_user_override_count(self, user_id: str, hours: int = None) -> int:
        """
        Get override count for user within time window.
        
        Args:
            user_id: User ID to check
            hours: Time window in hours (None = all time)
            
        Returns:
            Override count
        """
        return self.db.get_user_override_count(user_id, hours)
    
    def check_override_limits(self, user_id: str, username: str) -> Optional[str]:
        """
        Check if user is approaching or exceeding override limits.
        
        Args:
            user_id: User ID to check
            username: Username for logging
            
        Returns:
            Alert message if limits exceeded, None otherwise
        """
        # Check hourly limit
        count_hour = self.get_user_override_count(user_id, hours=1)
        if count_hour >= OverrideAlert.MAX_PER_HOUR:
            msg = f"LIMIT EXCEEDED: User {username} has {count_hour} overrides in the last hour (max: {OverrideAlert.MAX_PER_HOUR})"
            self.logger.error(msg)
            self._send_admin_alert(msg)
            return msg
        elif count_hour >= OverrideAlert.ALERT_THRESHOLD_HOUR:
            msg = f"WARNING: User {username} has {count_hour} overrides in the last hour (approaching limit of {OverrideAlert.MAX_PER_HOUR})"
            self.logger.warning(msg)
            self._send_admin_alert(msg)
        
        # Check daily limit
        count_day = self.get_user_override_count(user_id, hours=24)
        if count_day >= OverrideAlert.MAX_PER_DAY:
            msg = f"LIMIT EXCEEDED: User {username} has {count_day} overrides today (max: {OverrideAlert.MAX_PER_DAY})"
            self.logger.error(msg)
            self._send_admin_alert(msg)
            return msg
        elif count_day >= OverrideAlert.ALERT_THRESHOLD_DAY:
            msg = f"WARNING: User {username} has {count_day} overrides today (approaching limit of {OverrideAlert.MAX_PER_DAY})"
            self.logger.warning(msg)
            self._send_admin_alert(msg)
        
        # Check weekly limit
        count_week = self.get_user_override_count(user_id, hours=168)
        if count_week >= OverrideAlert.MAX_PER_WEEK:
            msg = f"LIMIT EXCEEDED: User {username} has {count_week} overrides this week (max: {OverrideAlert.MAX_PER_WEEK})"
            self.logger.error(msg)
            self._send_admin_alert(msg)
            return msg
        
        return None
    
    def _send_admin_alert(self, message: str):
        """
        Send alert to administrators (placeholder for future implementation).
        
        Args:
            message: Alert message
        """
        # TODO: Implement actual alerting system
        # Could be: Email, SMS, UI notification, etc.
        self.logger.critical(f"ADMIN ALERT: {message}")
        
        # For now, just log to a special alert file
        try:
            alert_file = "data/override_alerts.log"
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            with open(alert_file, 'a') as f:
                f.write(f"[{timestamp}] {message}\n")
        except Exception as e:
            self.logger.error(f"Error writing alert log: {e}")
    
    # ==================== OVERRIDE EXECUTION ====================
    
    def request_override(self, barcode: str, reference_id: str, counter_value: int,
                        original_error: str, expected_counter: int,
                        operator_user_id: str, operator_username: str,
                        quality_user_id: str, quality_username: str,
                        reason: str, comment: str = None) -> Tuple[bool, str]:
        """
        Process an override request from quality personnel.
        
        This records the override in the database for audit trail.
        The actual counter validation with override is handled by GlobalCounterManager.
        
        Args:
            barcode: Full barcode being overridden
            reference_id: Reference ID
            counter_value: Scanned counter value
            original_error: Original validation error message
            expected_counter: What counter was expected
            operator_user_id: Operator who scanned barcode
            operator_username: Operator name
            quality_user_id: Quality user authorizing override
            quality_username: Quality user name
            reason: Override reason (from predefined list)
            comment: Optional additional comment
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Record override in database
            success = self.db.add_override_record(
                barcode=barcode,
                override_user_id=quality_user_id,
                override_username=quality_username,
                reason=reason,
                original_error=original_error,
                expected_counter=expected_counter,
                scanned_counter=counter_value,
                comment=comment
            )
            
            if success:
                msg = f"Override authorized by {quality_username} for barcode {barcode}"
                self.logger.info(msg)
                return (True, msg)
            else:
                msg = "Failed to record override in database"
                self.logger.error(msg)
                return (False, msg)
                
        except Exception as e:
            msg = f"Error processing override: {str(e)}"
            self.logger.error(msg)
            return (False, msg)
    
    # ==================== OVERRIDE HISTORY & REPORTING ====================
    
    def get_override_history(self, limit: int = 100, offset: int = 0,
                            user_id: str = None, start_date: datetime = None,
                            end_date: datetime = None) -> List[Dict[str, Any]]:
        """
        Get override history with filtering.
        
        Args:
            limit: Maximum records to return
            offset: Number of records to skip
            user_id: Filter by quality user ID
            start_date: Filter by start date
            end_date: Filter by end date
            
        Returns:
            List of override records
        """
        records = self.db.get_override_history(limit, offset, user_id)
        
        # Apply date filtering if specified
        if start_date or end_date:
            filtered = []
            for record in records:
                # Parse timestamp
                try:
                    record_time = datetime.fromisoformat(record['override_timestamp'])
                    if start_date and record_time < start_date:
                        continue
                    if end_date and record_time > end_date:
                        continue
                    filtered.append(record)
                except:
                    # Include record if date parsing fails
                    filtered.append(record)
            
            return filtered
        
        return records
    
    def get_override_statistics(self, user_id: str = None) -> Dict[str, Any]:
        """
        Get override statistics for reporting.
        
        Args:
            user_id: Filter by specific user (None = all users)
            
        Returns:
            Dictionary with statistics
        """
        stats = {}
        
        if user_id:
            # Per-user statistics
            stats['user_id'] = user_id
            stats['total_overrides'] = self.get_user_override_count(user_id)
            stats['overrides_last_hour'] = self.get_user_override_count(user_id, hours=1)
            stats['overrides_last_day'] = self.get_user_override_count(user_id, hours=24)
            stats['overrides_last_week'] = self.get_user_override_count(user_id, hours=168)
            
            # Get most recent override
            history = self.db.get_override_history(limit=1, user_id=user_id)
            if history:
                stats['last_override'] = history[0]['override_timestamp']
            else:
                stats['last_override'] = None
        else:
            # System-wide statistics
            all_history = self.db.get_override_history(limit=10000)  # Get recent overrides
            
            stats['total_overrides'] = len(all_history)
            
            # Count overrides in different time windows
            now = time.time()
            hour_ago = now - 3600
            day_ago = now - 86400
            week_ago = now - 604800
            
            stats['overrides_last_hour'] = sum(1 for r in all_history if r['created_at'] >= hour_ago)
            stats['overrides_last_day'] = sum(1 for r in all_history if r['created_at'] >= day_ago)
            stats['overrides_last_week'] = sum(1 for r in all_history if r['created_at'] >= week_ago)
            
            # Most active users
            user_counts = {}
            for record in all_history:
                uid = record['override_user_id']
                user_counts[uid] = user_counts.get(uid, 0) + 1
            
            stats['top_users'] = sorted(user_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            
            # Most common reasons
            reason_counts = {}
            for record in all_history:
                reason = record['reason']
                reason_counts[reason] = reason_counts.get(reason, 0) + 1
            
            stats['top_reasons'] = sorted(reason_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return stats
    
    def get_override_reasons(self) -> List[str]:
        """
        Get list of predefined override reasons.
        
        Returns:
            List of reason strings
        """
        return [
            OverrideReason.REWORK,
            OverrideReason.PRODUCTION_ISSUE,
            OverrideReason.SYSTEM_ERROR,
            OverrideReason.SPECIAL_APPROVAL,
            OverrideReason.CUSTOM
        ]
    
    def export_override_report(self, filepath: str, start_date: datetime = None,
                              end_date: datetime = None) -> bool:
        """
        Export override history to CSV file for audit/analysis.
        
        Args:
            filepath: Path to output CSV file
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            True if successful
        """
        try:
            import csv
            
            # Get all override records
            records = self.get_override_history(limit=100000, start_date=start_date, end_date=end_date)
            
            if not records:
                self.logger.warning("No override records to export")
                return False
            
            # Write to CSV
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['override_timestamp', 'barcode', 'override_username', 
                            'reason', 'expected_counter', 'scanned_counter', 
                            'original_error', 'comment']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction='ignore')
                
                writer.writeheader()
                for record in records:
                    writer.writerow(record)
            
            self.logger.info(f"Override report exported: {filepath} ({len(records)} records)")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting override report: {e}")
            return False
    
    # ==================== UTILITY METHODS ====================
    
    def get_allowed_override_types(self) -> List[str]:
        """
        Get list of error types that can be overridden.
        
        Returns:
            List of overridable error types
        """
        return [
            "sequence_error"  # Only sequence errors can be overridden
        ]
    
    def can_override_error_type(self, error_type: str) -> bool:
        """
        Check if specific error type can be overridden.
        
        Args:
            error_type: Type of validation error
            
        Returns:
            True if overridable
        """
        return error_type in self.get_allowed_override_types()
    
    def close(self):
        """Cleanup resources."""
        if self.db:
            self.db.close()


# Module-level convenience function
def create_override_system(db_path: str = "data/counter.db") -> QualityOverrideSystem:
    """
    Factory function to create QualityOverrideSystem instance.
    
    Args:
        db_path: Path to counter database
        
    Returns:
        QualityOverrideSystem instance
    """
    return QualityOverrideSystem(db_path)

