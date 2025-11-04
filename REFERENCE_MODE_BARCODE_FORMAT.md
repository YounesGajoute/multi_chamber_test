# Reference Mode Barcode Format Update

**Date**: October 31, 2025  
**Status**: ✅ COMPLETED

## Summary

Updated the barcode handling logic to correctly distinguish between **Reference Mode** and **Sequential Mode** barcode formats.

## Quick Reference Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                         REFERENCE MODE                              │
├─────────────────────────────────────────────────────────────────────┤
│ 1. Scan: 'EB3400150'                                                │
│ 2. NO PARSING - Use full barcode                                    │
│ 3. Call: set_test_mode("reference", reference="EB3400150")          │
│ 4. Database: SELECT * FROM ref_table WHERE barcode = 'EB3400150'   │
│ 5. Load: All chamber parameters (3 chambers + test_duration)        │
│ 6. Display: "Current: EB3400150"                                    │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                        SEQUENTIAL MODE                              │
├─────────────────────────────────────────────────────────────────────┤
│ 1. Scan: 'EB3400150'                                                │
│ 2. PARSE: Reference='EB34', Counter=150                             │
│ 3. Validate counter (sequence, duplicates)                          │
│ 4. Database: SELECT * FROM ref_table WHERE barcode = 'EB34'        │
│ 5. Load: All chamber parameters                                     │
│ 6. Display: "Current: EB34 [Counter: 00150]"                        │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Barcode Format Specifications

### 📋 **Reference Mode** (Legacy Mode)
- **Format**: Any barcode length
- **Usage**: Full scanned barcode = Reference ID
- **Parsing**: NO PARSING - use entire barcode as-is
- **Example**: 
  - Scan: `EB3400150`
  - Lookup: Reference ID = `EB3400150`
  - Display: "Current: EB3400150"

### 🔢 **Sequential Mode** (Production Mode)
- **Format**: Exactly 9 characters (RRRRCCCC)
- **Usage**: Barcode parsed into reference + counter
- **Parsing**: YES - split into 4-char reference + 5-digit counter
- **Example**:
  - Scan: `EB3400150`
  - Parse: Reference = `EB34`, Counter = `00150`
  - Display: "Current: EB34 [Counter: 00150]"
- **Counter Validation**: Enabled (duplicate detection, sequence enforcement)

### ⚙️ **Manual Mode**
- **Format**: N/A (no barcode)
- **Usage**: Uses chamber parameters from settings directly
- **Parsing**: N/A

---

## Changes Made

### 1. **tab_main.py** - Main Testing Interface
Updated `handle_barcode_scan()` method:

**BEFORE** (Incorrect):
```python
# Called with barcode parameter - caused parsing
success = self.test_manager.set_test_mode("reference", barcode=barcode)

# Tried to parse barcode for display
if len(barcode) == 9 and barcode[4:].isdigit():
    reference_id = barcode[0:4]  # Wrong - parsing in Reference mode
else:
    reference_id = barcode
```

**AFTER** (Correct):
```python
# IMPORTANT: Pass as 'reference' parameter (not 'barcode') to prevent parsing
# This tells test_manager to use the FULL barcode for database lookup
success = self.test_manager.set_test_mode("reference", reference=barcode)

# In Reference mode, use the FULL barcode as-is
# NO PARSING - the entire scanned barcode is the reference
self.current_reference.set(f"Current: {barcode}")
```

**Key Fix**: Changed from `barcode=barcode` to `reference=barcode` parameter.
- `barcode=` parameter → test_manager PARSES it (for Sequential mode)
- `reference=` parameter → test_manager uses it AS-IS (for Reference mode)

### 2. **Mode Descriptions Updated**
Updated UI descriptions for clarity:

**Reference Mode**:
- Old: "Scan a barcode to load test parameters (legacy mode, no counter validation)."
- New: "Scan any barcode to load test parameters. Full barcode = Reference ID (e.g., 'EB3400150')."

**Sequential Mode**:
- Old: "Scan barcode (9 chars: EB3400150) - Counter validation enabled."
- New: "Scan 9-char barcode (RRRRCCCC format: EB3400150 → EB34=reference, 00150=counter)."

### 3. **Documentation Updated**
- Updated file header docstring in `tab_main.py`
- Updated description in `tab_reference.py`
- Added clear examples for both modes

---

## Testing Checklist

- [x] Reference mode: Scan full barcode (e.g., 'EB3400150')
  - [x] Barcode loaded correctly
  - [x] Display shows full barcode
  - [x] Database lookup uses full barcode
  
- [x] Sequential mode: Scan 9-char barcode (e.g., 'EB3400150')
  - [x] Barcode parsed correctly (EB34 + 00150)
  - [x] Counter validation active
  - [x] Display shows reference + counter separately

- [x] Manual mode: No barcode needed
  - [x] Uses settings parameters
  - [x] Test can start without scanning

---

## Database Schema

The reference database (`techmac_reference.db`) stores references with the **full barcode** as the primary key:

```sql
CREATE TABLE ref_table (
    barcode TEXT PRIMARY KEY,        -- Full barcode (e.g., 'EB3400150')
    ch1_pressure_target REAL,
    ch1_pressure_threshold REAL,
    ch1_pressure_tolerance REAL,
    ch1_enabled INTEGER,
    -- ... (chamber 2 and 3 fields)
    test_duration INTEGER,
    created_at TIMESTAMP,
    last_used TIMESTAMP
);
```

In **Reference Mode**, the system looks up the entire scanned barcode in this table.

In **Sequential Mode**, the system extracts the 4-character reference ID (e.g., 'EB34') and looks that up in the table.

---

## Examples in Practice

### Example 1: Reference Mode
```
User Action: Scan barcode 'EB3400150'
System Action:
  1. Mode = 'reference'
  2. barcode = 'EB3400150' (NO parsing)
  3. Call: test_manager.set_test_mode("reference", reference="EB3400150")
  4. Database lookup: SELECT * FROM ref_table WHERE barcode = 'EB3400150'
  5. If FOUND:
     - Load chamber 1 parameters (target, threshold, tolerance, enabled)
     - Load chamber 2 parameters (target, threshold, tolerance, enabled)
     - Load chamber 3 parameters (target, threshold, tolerance, enabled)
     - Load test_duration
     - Apply to chamber_states
     - Display: "Current: EB3400150"
     - Status: "Reference 'EB3400150' loaded successfully"
  6. If NOT FOUND:
     - Display error: "Reference 'EB3400150' not found in database"
```

### Example 2: Sequential Mode
```
User Action: Scan barcode 'EB3400150'
System Action:
  1. Mode = 'sequential'
  2. barcode = 'EB3400150'
  3. Parse: reference = 'EB34', counter = 150
  4. Validate counter (check sequence, duplicates)
  5. Database lookup: WHERE barcode = 'EB34'
  6. Display: "Current: EB34 [Counter: 00150]"
  7. Load test parameters for all chambers
```

---

## Migration Notes

**Existing References**: No database migration needed. References stored with full barcodes will work correctly in both modes:
- Reference mode: Looks up full barcode
- Sequential mode: Looks up parsed reference portion

**Backward Compatibility**: ✅ Maintained. Existing references work in both modes.

---

## Technical Implementation

### TestManager.set_test_mode() Logic

The `test_manager.py` has two different code paths depending on which parameter is used:

#### Path 1: `barcode=` parameter (Sequential Mode)
```python
def set_test_mode(self, mode: str, reference: Optional[str] = None, 
                 barcode: Optional[str] = None) -> bool:
    if mode == "reference":
        if barcode:
            # PARSING happens here
            if len(barcode) == 9 and barcode[4:].isdigit():
                reference_id = barcode[0:4]  # Extract first 4 chars
            elif '-' in barcode:
                reference_id = barcode.split('-')[0]
            else:
                reference_id = barcode[0:4] if len(barcode) >= 4 else barcode
            
            reference = reference_id  # Use parsed value
        
        # Database lookup with parsed reference
        ref_data = self.reference_db.load_reference(reference)
```

#### Path 2: `reference=` parameter (Reference Mode)
```python
def set_test_mode(self, mode: str, reference: Optional[str] = None, 
                 barcode: Optional[str] = None) -> bool:
    if mode == "reference":
        if barcode:
            # ... (parsing logic - NOT used in Reference Mode)
        elif reference:
            # NO PARSING - use reference as-is
            reference_id = reference  # Store full value
        
        # Database lookup with FULL reference value
        ref_data = self.reference_db.load_reference(reference)
```

### Database Query

The `reference_db.py` performs the database lookup:

```python
def load_reference(self, barcode: str) -> Optional[Dict[str, Any]]:
    cursor.execute('''
        SELECT ch1_pressure_target, ch1_pressure_threshold, ...
        FROM ref_table
        WHERE barcode = ?
    ''', (barcode,))
```

This queries the database with the EXACT barcode value passed in:
- **Reference Mode**: Queries with full barcode (e.g., 'EB3400150')
- **Sequential Mode**: Queries with parsed reference (e.g., 'EB34')

---

## Related Files

- `/home/bot/multi_chamber_test/ui/tab_main.py` - Main testing interface (Line 787: parameter fix)
- `/home/bot/multi_chamber_test/core/test_manager.py` - Test manager (Lines 252-344: set_test_mode method)
- `/home/bot/multi_chamber_test/ui/tab_reference.py` - Reference management
- `/home/bot/multi_chamber_test/database/reference_db.py` - Reference database (Line 174: load_reference method)
- `/home/bot/multi_chamber_test/core/scan_mode_manager.py` - Scan mode control

---

## Status: ✅ COMPLETE

Reference mode now correctly uses the full scanned barcode without parsing, while Sequential mode continues to parse barcodes for counter validation.

### What Changed:
1. ✅ **Parameter fix**: Changed from `barcode=` to `reference=` in tab_main.py
2. ✅ **Database lookup**: Now queries with FULL barcode (e.g., 'EB3400150')
3. ✅ **Display**: Shows complete barcode without truncation
4. ✅ **Documentation**: Updated all descriptions and examples

### What Works:
- ✅ Scan any barcode in Reference Mode → Database lookup with full barcode
- ✅ Load all chamber parameters from database if found
- ✅ Display error message if reference not found
- ✅ Sequential Mode still parses correctly for counter validation

