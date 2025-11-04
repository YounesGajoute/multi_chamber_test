# Sequential Mode - Quick Reference Guide

**Quick access guide for developers and operators**

---

## 🚀 QUICK START

### For Operators

1. **Ensure Sequential Mode is active** (check General Settings)
2. **Focus on barcode field** in Main Tab
3. **Scan barcode** (9 characters, e.g., `EB3400150`)
4. **Wait for validation** (~200ms)
5. **Check status** - Green = Success, Red = Error
6. **Press Start Test** when ready

### For Developers

```python
# Check if in Sequential mode
from multi_chamber_test.core.test_mode_manager import get_test_mode_manager
mode_manager = get_test_mode_manager()

if mode_manager.is_sequential_mode():
    # Full counter validation active
    print("Sequential mode with counter validation")
```

---

## 📊 QUICK FLOW

```
Scan → Validate → Load Reference → Update UI → Ready
 10ms    100ms         100ms          50ms      ✅
```

**Total Time:** ~250ms from scan to ready

---

## 🔍 BARCODE FORMAT

**Pattern:** `RRRRCCCC` (9 characters, NO DASH)

| Part | Length | Type | Example |
|------|--------|------|---------|
| Reference | 4 | Alphanumeric | `EB34` |
| Counter | 5 | Numeric (zero-padded) | `00150` |

**Valid Examples:**
- ✅ `EB3400150` (EB34, counter 150)
- ✅ `XY1200001` (XY12, counter 1)
- ✅ `AB9999999` (AB99, counter 99999)

**Invalid Examples:**
- ❌ `EB34-00150` (contains dash)
- ❌ `EB34150` (too short)
- ❌ `EB3400150A` (letter in counter)

---

## ✅ VALIDATION STEPS

Sequential mode performs **6 validation steps**:

1. **Format Check** - Must match `^([A-Z0-9]{4})(\d{5})$`
2. **Duplicate Check** - Barcode not scanned before
3. **Get Counter State** - Retrieve current counter
4. **Sequence Check** - Scanned = Expected (current + 1)
   - **Special case:** If counter = 0 (first scan), initialize from scanned value
5. **Update Counter** - Increment counter in database
6. **Record History** - Log scan with user and timestamp

### 🆕 First Scan Initialization

When counter = 0 and no last reference (fresh database or after reset):
- ✅ First scan **initializes** both counter AND reference (not validates)
- ✅ Example: Scan `EB3400150` → Counter=150, Reference=EB34
- ✅ Next scan must be counter+1 (e.g., `EB3400151` or `XY1200151`)
- ✅ Normal +1 validation applies after initialization

**Why?** Allows system deployment mid-production or after database reset.

---

## 🎯 UI ELEMENTS UPDATED

After successful validation, these UI elements update:

| Element | Before | After |
|---------|--------|-------|
| **Reference Display** | "No reference loaded" | "Current: EB34" |
| **Barcode Field** | "EB3400150" | "" (cleared) |
| **Status Bar** | "IDLE" | "✓ Barcode EB3400150 validated" (green) |
| **Counter Status** | "Counter: -----" | "Counter: 00150 \| Reference: EB34" |
| **Chamber Gauges** | Empty | Shows target pressures |
| **Start Button** | Disabled | **Enabled ✅** |

---

## ❌ ERROR TYPES

| Error | Cause | Can Override? |
|-------|-------|---------------|
| **Format Error** | Invalid barcode format | ❌ No |
| **Duplicate** | Already scanned | ❌ No |
| **Sequence Error** | Wrong counter value | ✅ Yes (Quality only) |
| **System Error** | Database/lock issue | ❌ No |

---

## 🔧 OVERRIDE SYSTEM

**Only for Sequence Errors**

### Who Can Override?
- ✅ Quality personnel
- ❌ Operators (need Quality approval)

### Override Process

1. **Scan wrong sequence** → Error appears
2. **Quality clicks "Override"**
3. **Select reason:**
   - Missed sequence
   - Rework - previous part failed
   - Production sequence issue
   - Other (specify)
4. **Enter credentials** (Quality username/password)
5. **Add comment** (optional but recommended)
6. **Apply override** → Reference loads with `[OVERRIDE]` badge

### Override Reasons

```python
OVERRIDE_REASONS = {
    'missed_sequence': 'Missed sequence',
    'rework': 'Rework - previous part failed',
    'production_issue': 'Production sequence issue',
    'other': 'Other (see comments)'
}
```

---

## 📁 KEY FILES

### UI Layer
- **`ui/tab_main.py`** - Main tab interface
- **`ui/main_tab_counter_integration.py`** - Sequential mode handler
- **`ui/quality_override_dialog.py`** - Override dialog

### Business Logic
- **`core/test_manager.py`** - Test orchestration
- **`core/global_counter_manager.py`** - Counter validation
- **`core/test_mode_manager.py`** - Mode management

### Database
- **`database/counter_db.py`** - Counter & scan history
- **`database/reference_db.py`** - Reference storage

---

## 🔧 KEY FUNCTIONS

### Entry Points

```python
# UI entry point
# File: ui/tab_main.py
def handle_barcode_scan(self, event=None):
    test_mode = self.settings_manager.get_setting('test_mode')
    if test_mode == "sequential":
        handle_barcode_scan_with_counter(self, event)

# Counter validation entry
# File: ui/main_tab_counter_integration.py
def handle_barcode_scan_with_counter(main_tab_instance, event=None):
    validation_result = main_tab_instance.test_manager.validate_barcode(
        barcode, user_id, username
    )
```

### Validation

```python
# Barcode validation router
# File: core/test_manager.py
def validate_barcode(self, barcode: str, user_id: str, username: str) -> Dict:
    if mode_manager.is_sequential_mode():
        return self.counter_manager.validate_scan(barcode, user_id, username)

# Counter validation engine
# File: core/global_counter_manager.py
def validate_scan(self, barcode: str, user_id: str, username: str) -> Dict:
    # 6-step validation process
    validate_barcode_format(barcode)
    check_duplicate(barcode)
    state = db.get_counter_state()
    validate_sequence(counter_value, state['current_counter'])
    db.update_counter(counter_value, state['version'])
    db.record_scan(barcode, reference_id, counter_value, user_id, username)
```

### Reference Loading

```python
# Reference loading
# File: core/test_manager.py
def set_test_mode(self, mode: str, reference: str = None) -> bool:
    ref_data = self.reference_db.load_reference(reference)
    
    # Apply parameters
    self.current_reference = reference
    self.test_duration = ref_data['test_duration']
    
    for i, chamber in enumerate(ref_data['chambers']):
        self.chamber_states[i].enabled = chamber['enabled']
        self.chamber_states[i].pressure_target = chamber['pressure_target']
        # ... more parameters
```

### UI Update

```python
# UI update after validation
# File: ui/main_tab_counter_integration.py
def _load_reference_after_validation(main_tab_instance, validation_result):
    # Update UI elements
    main_tab_instance.current_reference.set(f"Current: {reference_id}")
    main_tab_instance.barcode_var.set("")
    main_tab_instance.update_status("IDLE", f"✓ Barcode {barcode} validated")
    _update_counter_status_display(main_tab_instance, counter_value, reference_id)
    main_tab_instance.update_all()
```

---

## 🗄️ DATABASE STRUCTURE

### Counter State Table
```sql
CREATE TABLE counter_state (
    current_counter INTEGER NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 0,
    last_updated TIMESTAMP,
    last_user TEXT
);
```

### Scan History Table
```sql
CREATE TABLE scan_history (
    id INTEGER PRIMARY KEY,
    barcode TEXT NOT NULL UNIQUE,
    reference_id TEXT NOT NULL,
    counter_value INTEGER NOT NULL,
    user_id TEXT NOT NULL,
    username TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    test_result_id INTEGER,
    override_applied BOOLEAN DEFAULT 0,
    override_id TEXT
);
```

### Reference Table
```sql
CREATE TABLE references (
    barcode TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    test_duration INTEGER NOT NULL,
    created_by TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE reference_chambers (
    id INTEGER PRIMARY KEY,
    reference_barcode TEXT NOT NULL,
    chamber_number INTEGER NOT NULL,
    enabled BOOLEAN NOT NULL,
    pressure_target REAL NOT NULL,
    pressure_threshold REAL NOT NULL,
    pressure_tolerance REAL NOT NULL,
    FOREIGN KEY (reference_barcode) REFERENCES references(barcode)
);
```

---

## 🐛 TROUBLESHOOTING

### Problem: "Invalid barcode format"
**Solution:** Ensure barcode is exactly 9 characters with no dash
- Correct: `EB3400150`
- Wrong: `EB34-00150`

### Problem: "Duplicate barcode"
**Solution:** Barcode already used. Check scan history or contact Quality for override.

### Problem: "Sequence error"
**Solution:** 
1. Verify you scanned the correct barcode
2. If barcode is correct, contact Quality for override
3. Quality can override with proper authorization

### Problem: "System error"
**Solution:**
1. Try scanning again (may be temporary)
2. Check database connection
3. Check logs for details
4. Contact IT if persistent

### Problem: UI not updating after scan
**Solution:**
1. Check test mode is "sequential" in settings
2. Verify barcode field has focus
3. Check logs for errors
4. Restart application if needed

---

## 📈 STATISTICS

### Get Counter Statistics

```python
# Get current statistics
stats = counter_manager.get_statistics()

# Returns:
{
    'current_counter': 150,
    'total_scans': 1523,
    'scans_today': 42,
    'scans_this_week': 287,
    'last_scan_time': '2025-10-31 14:23:45',
    'last_scan_user': 'operator_john',
    'overrides_today': 2
}
```

### View in UI

Counter status display shows:
```
Counter: 00150 | Reference: EB34 | Scans Today: 42
```

---

## 🔒 PERMISSIONS

### Role Requirements

| Action | Required Role | Permission Check |
|--------|---------------|------------------|
| **Scan barcode** | Operator | `OPERATOR` |
| **View history** | Operator | `OPERATOR` |
| **Override error** | Quality | `QUALITY` or `MAINTENANCE` |
| **Change mode** | Admin | `MAINTENANCE` |
| **Edit references** | Admin | `MAINTENANCE` |

### Check Permissions

```python
from multi_chamber_test.core.roles import check_counter_override_permission

# Check if user can override
if check_counter_override_permission():
    # Show override option
    pass
```

---

## 📝 LOGGING

### Log Levels

- **INFO:** Normal scans, reference loads
- **WARNING:** Overrides applied, mode changes
- **ERROR:** Validation failures, database errors
- **CRITICAL:** System failures

### Log Locations

- **Application logs:** `logs/multi_chamber_test_YYYYMMDD.log`
- **Counter logs:** Integrated in application log with `GlobalCounterManager` prefix
- **Override logs:** Integrated with `QualityOverrideSystem` prefix

### Example Log Entries

```
2025-10-31 14:23:45 - GlobalCounterManager - INFO - Barcode EB3400150 validated successfully
2025-10-31 14:23:45 - TestManager - INFO - Reference EB34 loaded successfully
2025-10-31 14:23:45 - MainTab - INFO - UI updated with reference EB34

2025-10-31 14:25:30 - GlobalCounterManager - ERROR - Sequence error: expected 00150, got 00152
2025-10-31 14:26:15 - QualityOverrideSystem - WARNING - Override applied by quality_sarah for barcode EB3400152: rework
```

---

## 🎓 TESTING

### Test Sequential Mode

```python
# Test validation
barcode = "EB3400150"
result = test_manager.validate_barcode(barcode, "test_user", "test_user")
assert result['valid'] == True
assert result['reference_id'] == "EB34"
assert result['counter_value'] == 150

# Test reference loading
success = test_manager.set_test_mode("reference", reference="EB34", barcode=barcode)
assert success == True
assert test_manager.current_reference == "EB34"
assert test_manager.current_barcode == "EB3400150"
```

### Mock Mode

For development/testing without real hardware:

```bash
python main.py --test --login
```

This uses mock GPIO and allows testing the complete flow.

---

## 📚 FURTHER READING

- **Complete Flow Documentation:** `SEQUENTIAL_MODE_FLOW_COMPLETE.md`
- **3 Test Modes Overview:** `THREE_TEST_MODES_COMPLETE.md`
- **Counter System Details:** `COUNTER_SYSTEM_COMPLETE.md`
- **Database Schema:** `DATABASE_SCHEMA_UPGRADE_ANALYSIS.md`

---

**Last Updated:** October 31, 2025  
**Version:** 1.0


