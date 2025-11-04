# SEQUENTIAL SCAN OPTION
## Software Items Summary

**Project:** Chamber Test System Enhancement  
**Client:** Lear Team – Grommet EB & Body Lines  
**Author:** Younes Gajoute (Techma)  
**Date:** October 2025  
**Version:** 1.0 – Awaiting Customer Approval  

Document Contact:  
Younes Gajoute  
younes.gajoute@techma.ma  
066279965

## EXECUTIVE SUMMARY

The Sequential Scan Option requires targeted enhancements to current software. This document provides
detailed descriptions of each software component that will be created or modified, facilitating seamless
integration into the existing Chamber Test System.

| **Category** | **Count** |
|--------------|-----------|
| New Core Modules | 3 |
| Modified Core Modules | 3 |
| New UI Components | 3 |
| Modified UI Components | 2 |
| New Database Tables | 4 |
| Modified Database Tables | 3 |
| Configuration Files | 2 |
| Migration Scripts | 16 |
| **Total Items** | **51** |

## SECTION 1: NEW COMPONENTS (13 Items)

### 1.1 GlobalCounterManager
**Type:** Core System Module  
**Purpose:** Central engine that manages the sequential counter validation system.

**What It Does:**
- Validates all 9-digit barcodes (format: XXXX-YYYYY)
- Enforces the +1 increment rule (counter must advance by exactly one)
- Detects and rejects duplicate barcodes
- Prevents backward counter movement
- Manages counter reset at 99999 → 00001
- Maintains global counter state across all references
- Provides thread-safe operations for multi-threaded environments

**Key Features:**

| **Feature** | **Description** |
|-------------|-----------------|
| Format Validation | Ensures barcode is exactly 9 digits with proper structure |
| Sequence Enforcement | Accepts only sequential scans (+1 increment) |
| Duplicate Prevention | Checks against complete scan history |
| State Persistence | Saves counter position to database after each scan |
| Recovery Mechanism | Rebuilds counter state from history if corrupted |

### 1.2 QualityOverrideSystem
**Type:** Core System Module  
**Purpose:** Manages authorized quality personnel overrides when validation errors occur (rework scenarios).

**What It Does:**
- Verifies the user has quality permissions before allowing override
- Enforces re-authentication for each override action
- Monitors override frequency per user
- Logs all override actions with complete audit trail

**Key Features:**
- Permission Checking: Only authorized quality personnel can override
- Re-Authentication: Password required for each override (security)
- Audit Logging: Every override permanently recorded with full details

### 1.3 ScanModeManager
**Type:** Core System Module  
**Purpose:** Controls the system's operating mode and validation behavior.

**What It Does:**
- Manages two operating modes: Simple Mode (legacy) and Counter Mode (new)
- Stores mode configuration settings
- Provides emergency bypass controls if needed
- Handles mode switching without data loss

**Operating Modes:**

| **Feature** | **Simple Mode** | **Counter Mode** |
|-------------|----------------|------------------|
| Counter validation | Disabled | Enabled |
| Duplicate detection | No | Yes |
| Sequence enforcement | No | Yes |
| Override system | N/A | Active |
| Use case | Backward compatibility | Full traceability |

**Key Features:**
- Easy Mode Switching: Admin can toggle between modes via settings
- Safe Transitions: Mode changes don't affect ongoing tests
- Emergency Fallback: Can disable validation temporarily if critical issue
- Configuration Persistence: Mode settings saved and restored on restart

### 1.4 CounterDatabase with 3 New Tables
**Type:** New Database Module  
**Database:** counter.db (SQLite)  
**Purpose:** Dedicated database for counter state, scan history, and override tracking.

**Table 1: counter_state**
- Purpose: Stores current global counter position
- Records: Single row (global state)
- Key Fields:
  - Current counter value (0-99999)
  - Last scanned barcode
  - Last reference ID
  - Reset pending flag
  - Total scan count

**Table 2: scan_history**
- Purpose: Complete audit trail of every barcode scan
- Records: One per scan (grows continuously)
- Key Fields:
  - Full 9-digit barcode (unique)
  - Reference ID (4 digits)
  - Counter value (5 digits)
  - Scan timestamp
  - User who scanned
  - Override applied (yes/no)
  - Test result link

**Table 3: counter_overrides**
- Purpose: Detailed record of all quality overrides
- Records: One per override action
- Key Fields:
  - Barcode that was overridden
  - Override timestamp
  - User who authorized
  - Original validation error
  - Test result (after override)

**Database Size Estimates:**
- Estimated size: ~150 MB per year
- Archiving: Automatic for historical data

### 1.5 ScanModeSection UI
**Type:** User Interface Component  
**Purpose:** New settings panel for configuring and monitoring the counter system.

**What It Provides:**

**Configuration Panel:**
- Mode selection: Simple vs Counter
- Enable/disable validation rules
- Configure override limits
- Configure archiving settings

**Counter Status Dashboard:**
- Current Counter: 00147
- Total Scans Today: 523
- Last Reference: 1234
- System Mode: Counter (Active)

**Scan History Viewer:**
- Filterable table (by date, reference, user)
- Search functionality
- Export capabilities
- Shows success/failures
- Override indicators

**Admin Controls (Admin only):**
- Manual counter reset button
- Clear history function
- Manual counter set

### 1.6 QualityOverrideDialog
**Type:** User Interface Component  
**Purpose:** Pop-up dialog for quality personnel to authorize overrides.

**Dialog Elements:**

**Error Information Display:**
- Barcode: EB34-00147
- Error: Duplicate barcode detected
- Previously scanned: 2025-10-14 10:23
- By operator: Hamid
- Test result: FAIL

**Authentication Section:**
- Username field
- Password field (supports keyboard or barcode input)
- Cancel button
- Authorize Override button

**Key Features:**
- Shows complete error context
- Requires password re-entry for security (supports keyboard or barcode input)
- Clear visual feedback for authorization status

### 1.7 Enhanced UI Components
**Type:** User Interface Enhancements  
**Multiple Files:** Various UI modules  
**Purpose:** Visual enhancements across the system to display counter information.

**Enhancements Include:**

**Counter Status Bar (Main Screen):**
- Status: Ready | Counter: 00147 | Reference: 1234 | Scans: 523

**Visual Feedback Indicators:**
- ✓ Green checkmark: Scan accepted
- ■ Yellow warning: Override applied
- ✗ Red X: Validation failed

**Enhanced Error Messages:**
- Instead of: 'Barcode error'
- New: 'Counter Sequence Error  
  Expected: 00148  
  Scanned: 00150  
  Scan the next barcode in sequence (00148)  
  Or contact your supervisor for assistance'

**Override Badge:**
- [■ OVERRIDE SESSION] displayed on screen during overridden test

## SECTION 2: MODIFIED COMPONENTS (6 Items)

### 2.1 TestManager
**Type:** Core System Module (MODIFIED)  
**File:** core/test_manager.py  
**Current Function:** Orchestrates test execution, manages chamber states, and saves results.

**What Changes:**

**New Attributes Added:**
```python
self.current_barcode = None # Full 9-digit barcode
self.current_counter = None # Counter value (5 digits)
self.counter_override = False # Was override used?
```

**Modified Methods:**

| **Method** | **Before** | **After** | **Why** |
|------------|------------|-----------|---------|
| set_test_mode() | Accepted full barcode as reference | Accepts only 4-digit reference ID | Counter system extracts reference ID from 9-digit barcode |
| start_test() | Started test immediately | Verifies counter loaded and valid before starting | Ensures counter validation completed |
| save_test_result() | Saved basic test data | Includes barcode, counter, override flag in results | Complete traceability linking test to barcode |

### 2.2 RoleManager
**Type:** Core System Module (EXTENDED)  
**Current Function:** Manages user authentication and role-based permissions.

**What Changes:**

**New Role Added:** QUALITY

**Role Hierarchy:**  
NONE (0) → OPERATOR (1) → MAINTENANCE (2) → QUALITY (2.5) → ADMIN (3)

**Quality Role Permissions:**
- View counter history
- Override validation errors
- Approve test reruns

**New Permission Types:**

| **Permission** | **Description** |
|----------------|-----------------|
| counter_override | Can bypass validation errors |
| test_rerun | Can authorize retesting same barcode |
| counter_history_view | Can view scan history |
| counter_reset | Can reset counter (admin only) |
| counter_config | Can configure scan mode (admin only) |

**New Methods Added:**
- has_quality_permission() – Check quality-specific permissions
- get_user_quality_level() – Get user's quality access level
- increment_override_count() – Track override usage per user

### 2.3 SettingsManager
**Type:** Core System Module (EXTENDED)  
**File:** config/settings.py  
**Current Function:** Manages all system configuration settings.

**What Changes:**

**New Settings Added:**
```python
'scan_mode': 'counter' # or 'simple'
'counter_validation_enabled': True
'enforce_sequential': True
'block_duplicates': True
'auto_reset': True
```

**New Methods Added:**
- get_scan_mode() – Returns current scan mode
- set_scan_mode() – Changes scan mode
- get_counter_settings() – Returns all counter-related settings
- get_override_settings() – Returns override configuration

New configuration options available in Settings → Scan Mode section.

### 2.4 MainTab
**Type:** User Interface Module (MAJOR MODIFICATIONS)  
**Current Function:** Main test execution screen where operators work.

**What Changes:**

**Visual Changes:**
- Counter Status Display (new, always visible): Counter: 00147 | Reference: 1234 | Ready
- Enhanced Barcode Input (improved feedback): Immediate validation feedback, Visual success/error indicators, Progress spinner during validation
- Error Display (clearer messages): Override button (if authorized)

**Workflow Changes:**

| **OLD WORKFLOW** | **NEW WORKFLOW** |
|------------------|------------------|
| 1. Scan barcode<br>2. Load Reference<br>3. Start Test<br>4. View Results | 1. Scan barcode<br>2. Validate Counter<br>3. If valid → Load Reference<br>4. If error → Check Permission<br> - Quality role → Show override dialog<br> - Operator role → Display error, wait for new scan<br>5. Start Test<br>6. View Results |

**Impact by Role:**
- For Operators: Nearly transparent – slightly more feedback
- For Quality: New override capability when needed
- For Everyone: Better error messages and guidance

### 2.5 UserSection
**Type:** User Interface Module (EXTENDED)  
**File:** ui/settings/user_section.py  
**Current Function:** User management settings panel.

**What Changes:**

**New Subsection:** Quality Permissions – Configure user quality levels and permissions  
**New Subsection:** Override Activity Log – View all override actions with details:
- Date/Time of override
- User who performed override
- Barcode affected
- Test result

### 2.6 PrinterManager
**Type:** Hardware Interface Module (MODIFIED)  
**Current Function:** Generates and prints test result labels.

**What Changes:**

**Label Barcode Field:**
```python
# OLD CODE:
barcode = 'G' + reference_id # Added 'G' prefix

# NEW CODE:
barcode = test_result['barcode'] # Use exact 9-digit barcode
```

## SECTION 3: CONFIGURATION FILES (2 New)

### 3.1 scan_mode.json
**Type:** JSON Configuration File  
**Purpose:** Stores all counter system configuration settings.

**Key Settings Explained:**
- mode: 'simple' or 'counter' (system operating mode)
- enforce_sequential: Requires +1 increment (true/false)

### 3.2 quality_permissions.json
**Type:** JSON Configuration File  
**File:** config/quality_permissions.json  
**Purpose:** Defines quality permissions and override reasons.

**Key Settings Explained:**
- quality_level: 0=None, 1=Viewer, 2=Controller, 3=Admin
- quality_permissions: List of allowed actions
- override_reasons: Predefined reasons shown in override dialog

## SECTION 4: DATABASE CHANGES

### 4.1 New Database: counter.db
**Type:** SQLite Database (NEW)  
**File:** data/counter.db  
**Purpose:** Dedicated database for counter system – separate from test results for performance.

**Size & Performance:**
- Initial size: ~1 MB (empty)
- Automatic backup: Every week
- Checkpoint: Every 100 scans
- Data rolling when storage limit (250 MB) is reached
- Maximum two backup files

**Backup Strategy:**
- Automatic: Every 100 scans
- Automatic backup: Every week
- Before counter reset
- Before software updates

### 4.2 Three New Tables
**Table 1: counter_state**  
Records: 1 (single row with global state)

| **Column** | **Type** | **Purpose** |
|------------|----------|-------------|
| current_counter | INTEGER | Current counter position (0-99999) |
| last_barcode | TEXT | Last successfully scanned barcode |
| last_reference_id | TEXT | Last reference ID (4 digits) |
| reset_pending | BOOLEAN | True when counter = 99999 |
| last_updated | TIMESTAMP | When counter last changed |
| scan_count | INTEGER | Total scans since system start |

Growth: Never grows (always 1 row)

**Table 2: scan_history**  
Records: One per barcode scan (grows continuously)

| **Column** | **Type** | **Purpose** |
|------------|----------|-------------|
| id | INTEGER | Unique record ID |
| barcode | TEXT | Full 9-digit barcode (UNIQUE) |
| reference_id | TEXT | Extracted reference (4 digits) |
| counter_value | INTEGER | Extracted counter (5 digits) |
| scanned_at | TIMESTAMP | When scanned |
| user_id | TEXT | Who scanned it |
| override_applied | BOOLEAN | Was override used? |
| test_result | INTEGER | Pass/Fail (linked to test_results) |
| reset_event | BOOLEAN | Was this a reset scan? |

Size: Max 250 MB  
Archiving: 1 month moved to archive automatically. Max two archive files.

**Table 3: counter_overrides**  
Records: One per quality override action

| **Column** | **Type** | **Purpose** |
|------------|----------|-------------|
| id | INTEGER | Unique record ID |
| barcode | TEXT | Barcode that was overridden |
| override_timestamp | TIMESTAMP | When override occurred |
| override_user_id | TEXT | Who authorized |
| override_username | TEXT | User's display name |
| reason | TEXT | Selected reason |
| comment | TEXT | Additional details (optional) |
| test_result | INTEGER | Test outcome after override |

Size: Max 50 MB  
Archiving: 1 month moved to archive automatically. Max two archive files.

### 4.3 Three Modified Tables
**Modified Table 1: test_results**  
Location: test_results.db  
New Columns Added:

| **Column** | **Type** | **Purpose** |
|------------|----------|-------------|
| barcode | TEXT | Full 9-digit barcode |
| reference_id | TEXT | Extracted 4-digit reference |
| counter_value | INTEGER | Extracted 5-digit counter |
| counter_override | BOOLEAN | Was override applied? |
| override_reason | TEXT | Override reason (if applicable) |

Why: Links test results to specific barcode scan for complete traceability

**Modified Table 2: users**  
Location: users.db  
New Columns Added:

| **Column** | **Type** | **Purpose** |
|------------|----------|-------------|
| quality_level | INTEGER | 0-3 (quality permission level) |
| override_count | INTEGER | Total overrides by this user |
| last_override_date | TIMESTAMP | When last override performed |

Why: Tracks quality permissions and override activity per user

**Modified Table 3: role_permissions**  
Location: users.db  
New Rows Added:
```
('QUALITY', 'counter_override')
('QUALITY', 'test_rerun')
('QUALITY', 'counter_history_view')
('ADMIN', 'counter_reset')
('ADMIN', 'counter_config')
```

Why: Defines new permissions for quality control functions

### 4.4 Migration Scripts (16 Total)
**Forward Migration Scripts (8 scripts):**
- 001_create_counter_database.sql – Creates counter.db database file, Sets up database parameters
- 002_create_counter_state_table.sql – Creates counter_state table, Inserts initial row (counter = 0)
- 003_create_scan_history_table.sql – Creates scan_history table with indexes
- 004_create_counter_overrides_table.sql – Creates counter_overrides table, Sets up foreign key relationships
- 005_alter_test_results.sql – Adds barcode, reference_id, counter_value columns, Adds counter_override, override_reason columns, Creates new indexes
- 006_alter_users_table.sql – Adds quality_level column, Adds override_count, last_override_date columns, Creates indexes
- 007_insert_quality_permissions.sql – Adds QUALITY role permissions, Adds ADMIN counter permissions

**Rollback Scripts (8 scripts):**
- rollback_001.sql through rollback_008.sql
- Reverse each migration in opposite order
- Ensures safe rollback if issues occur

### 4.5 Performance Indexes (15+ indexes)
**Purpose:** Optimize database query performance  
**Key Indexes Created:**

On scan_history:
1. Unique index on barcode (fast duplicate checking)
2. Index on counter_value (fast sequence validation)
3. Index on scanned_at DESC (recent scans quickly)
4. Index on reference_id (filter by reference)
5. Index on user_id (filter by user)
6. Partial index on override_applied = 1 (fast override queries)

On counter_overrides:
7. Index on override_user_id (user activity)
8. Index on override_timestamp DESC (recent overrides)
9. Index on barcode (find override for specific barcode)
10. Index on reason (analyze override patterns)

On test_results:
11. Index on barcode (link test to scan)
12. Index on counter_value (counter-based queries)
13. Index on reference_id (reference-based queries)
14. Partial index on counter_override = 1 (overridden tests)

## SUMMARY TABLE

| **Category** | **New** | **Modified** | **Total** |
|--------------|---------|--------------|-----------|
| Core Modules | 3 | 3 | 6 |
| UI Components | 3 | 2 | 5 |
| Database Objects | 4 tables | 3 tables | 7 tables |
| Configuration Files | 2 | 0 | 2 |
| Migration Scripts | 16 | 0 | 16 |
| Indexes | 15+ | 0 | 15+ |
| **TOTAL ITEMS** | **43** | **8** | **51** |

## INTEGRATION APPROACH

### Phase 1: Development & Testing
- Build all new components
- Modify existing components
- Create migration scripts
- Comprehensive testing

### Phase 2: Pilot Deployment
- Deploy to real device test
- Monitor closely, adjust as needed

### Phase 3: Full Deployment
- Deploy to machines sequentially