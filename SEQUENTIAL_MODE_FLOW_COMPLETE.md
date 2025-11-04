# Sequential Mode - Reference Loading & UI Reaction Flow

**Complete Technical Documentation**  
**Date:** October 31, 2025  
**System:** Multi-Chamber Test Application

---

## 📋 TABLE OF CONTENTS

1. [Overview](#overview)
2. [Sequential Mode Flow Diagram](#sequential-mode-flow-diagram)
3. [Barcode Format](#barcode-format)
4. [Step-by-Step Flow](#step-by-step-flow)
5. [Reference Loading Process](#reference-loading-process)
6. [UI Reaction Flow](#ui-reaction-flow)
7. [Code Implementation](#code-implementation)
8. [Error Handling](#error-handling)
9. [Override System Integration](#override-system-integration)

---

## OVERVIEW

**Sequential Mode** is the production mode with full counter validation, duplicate detection, and complete audit trail. When a barcode is scanned:

1. **Counter validation** is performed first
2. If validation passes, **reference data is loaded** from database
3. **UI updates** to reflect loaded reference and counter status
4. Test is **ready to run** with validated parameters

### Key Differences from Other Modes

| Feature | Manual | Reference | **Sequential** |
|---------|--------|-----------|----------------|
| Barcode Required | ❌ No | ✅ Yes | ✅ Yes |
| Reference Database | ❌ No | ✅ Yes | ✅ Yes |
| Counter Validation | ❌ No | ❌ No | **✅ Yes** |
| Duplicate Detection | ❌ No | ❌ No | **✅ Yes** |
| Sequence Enforcement | ❌ No | ❌ No | **✅ Yes (+1)** |
| Override System | ❌ No | ❌ No | **✅ Yes** |

---

## SEQUENTIAL MODE FLOW DIAGRAM

```
┌─────────────────────────────────────────────────────────────────┐
│                    SEQUENTIAL MODE WORKFLOW                      │
└─────────────────────────────────────────────────────────────────┘

                    ┌────────────────────┐
                    │  Operator Scans    │
                    │  Barcode           │
                    │  (e.g., EB3400150) │
                    └──────────┬─────────┘
                               │
                               ▼
          ┌────────────────────────────────────────┐
          │  MainTab.handle_barcode_scan()         │
          │  - Gets test mode from settings        │
          │  - Detects "sequential" mode           │
          └────────────┬───────────────────────────┘
                       │
                       ▼
          ┌────────────────────────────────────────┐
          │  handle_barcode_scan_with_counter()    │
          │  (ui/main_tab_counter_integration.py)  │
          │  - Gets barcode from UI                │
          │  - Gets current user info              │
          └────────────┬───────────────────────────┘
                       │
                       ▼
          ┌────────────────────────────────────────┐
          │  TestManager.validate_barcode()        │
          │  - Checks test mode                    │
          │  - Routes to counter manager           │
          └────────────┬───────────────────────────┘
                       │
                       ▼
╔══════════════════════════════════════════════════════════════════╗
║              COUNTER VALIDATION (Sequential Only)                ║
╚══════════════════════════════════════════════════════════════════╝
                       │
          ┌────────────▼───────────────────────────┐
          │  GlobalCounterManager.validate_scan()  │
          │  (core/global_counter_manager.py)      │
          └────────────┬───────────────────────────┘
                       │
                   ┌───┴────┐
                   │ STEP 1 │  Format Validation
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  validate_barcode_format()             │
          │  - Pattern: ^([A-Z0-9]{4})(\d{5})$     │
          │  - Example: EB34 + 00150               │
          │  - Returns: reference_id, counter      │
          └────────────┬───────────────────────────┘
                       │ ✅ Valid Format
                       │
                   ┌───┴────┐
                   │ STEP 2 │  Duplicate Check
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  check_duplicate()                     │
          │  - Queries scan history database       │
          │  - Rejects if barcode used before      │
          └────────────┬───────────────────────────┘
                       │ ✅ Not Duplicate
                       │
                   ┌───┴────┐
                   │ STEP 3 │  Get Counter State
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  db.get_counter_state()                │
          │  - current_counter: 149                │
          │  - version: 1023 (for optimistic lock) │
          │  - Retry logic (3 attempts)            │
          └────────────┬───────────────────────────┘
                       │ ✅ State Retrieved
                       │
                   ┌───┴────┐
                   │ STEP 4 │  Sequence Validation
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  validate_sequence()                   │
          │  - If counter = 0: INITIALIZE mode     │
          │    → Accept any counter to initialize  │
          │  - Else: Expected = current + 1        │
          │  - Result: ✅ VALID                    │
          └────────────┬───────────────────────────┘
                       │ ✅ Sequence Valid
                       │
                   ┌───┴────┐
                   │ STEP 5 │  Update Counter State
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  db.update_counter()                   │
          │  - new_counter: 150                    │
          │  - version: 1023 → 1024                │
          │  - timestamp: 2025-10-31 14:23:45      │
          │  - Optimistic locking (retry on fail)  │
          └────────────┬───────────────────────────┘
                       │ ✅ Counter Updated
                       │
                   ┌───┴────┐
                   │ STEP 6 │  Record Scan History
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  db.record_scan()                      │
          │  - barcode: EB3400150                  │
          │  - reference_id: EB34                  │
          │  - counter: 150                        │
          │  - user_id: operator123                │
          │  - timestamp: 2025-10-31 14:23:45      │
          │  - Complete audit trail                │
          └────────────┬───────────────────────────┘
                       │ ✅ Scan Recorded
                       │
                       ▼
          ┌────────────────────────────────────────┐
          │  Return validation_result:             │
          │  {                                     │
          │    'valid': True,                      │
          │    'barcode': 'EB3400150',             │
          │    'reference_id': 'EB34',             │
          │    'counter_value': 150,               │
          │    'previous_counter': 149,            │
          │    'message': 'Validation successful'  │
          │  }                                     │
          └────────────┬───────────────────────────┘
                       │
╔══════════════════════════════════════════════════════════════════╗
║                    REFERENCE LOADING                             ║
╚══════════════════════════════════════════════════════════════════╝
                       │
          ┌────────────▼───────────────────────────┐
          │  _load_reference_after_validation()    │
          │  (ui/main_tab_counter_integration.py)  │
          └────────────┬───────────────────────────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  TestManager.set_test_mode()           │
          │  - mode: "reference"                   │
          │  - reference: "EB34"                   │
          │  - barcode: "EB3400150"                │
          └────────────┬───────────────────────────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  ReferenceDatabase.load_reference()    │
          │  - Query: SELECT * FROM references     │
          │           WHERE barcode = 'EB34'       │
          └────────────┬───────────────────────────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  Returns reference data:               │
          │  {                                     │
          │    'barcode': 'EB34',                  │
          │    'name': 'Product XYZ Test',         │
          │    'test_duration': 300,               │
          │    'chambers': [                       │
          │      {                                 │
          │        'enabled': True,                │
          │        'pressure_target': 150.0,       │
          │        'pressure_threshold': 148.0,    │
          │        'pressure_tolerance': 2.0       │
          │      },                                │
          │      { ... chamber 2 ... },            │
          │      { ... chamber 3 ... }             │
          │    ]                                   │
          │  }                                     │
          └────────────┬───────────────────────────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  TestManager applies parameters:       │
          │  - current_reference = "EB34"          │
          │  - test_duration = 300                 │
          │  - current_barcode = "EB3400150"       │
          │  - current_counter = 150               │
          │                                        │
          │  For each chamber:                     │
          │  - chamber_states[i].enabled           │
          │  - chamber_states[i].pressure_target   │
          │  - chamber_states[i].pressure_threshold│
          │  - chamber_states[i].pressure_tolerance│
          └────────────┬───────────────────────────┘
                       │
╔══════════════════════════════════════════════════════════════════╗
║                        UI REACTION                               ║
╚══════════════════════════════════════════════════════════════════╝
                       │
          ┌────────────▼───────────────────────────┐
          │  UI Update Sequence                    │
          └────────────┬───────────────────────────┘
                       │
                   ┌───┴────┐
                   │ UPDATE │  1. Reference Display
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  current_reference.set()               │
          │  "Current: EB34"                       │
          │  - Updates reference label in UI       │
          └────────────┬───────────────────────────┘
                       │
                   ┌───┴────┐
                   │ UPDATE │  2. Clear Barcode Field
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  barcode_var.set("")                   │
          │  - Clears entry field for next scan    │
          └────────────┬───────────────────────────┘
                       │
                   ┌───┴────┐
                   │ UPDATE │  3. Status Message
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  update_status("IDLE", message)        │
          │  "✓ Barcode EB3400150 validated"       │
          │  - Updates status bar                  │
          │  - Changes background color (green)    │
          └────────────┬───────────────────────────┘
                       │
                   ┌───┴────┐
                   │ UPDATE │  4. Counter Status Display
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  _update_counter_status_display()      │
          │  "Counter: 00150 | Reference: EB34     │
          │   | Scans Today: 42"                   │
          │  - Updates counter info bar            │
          └────────────┬───────────────────────────┘
                       │
                   ┌───┴────┐
                   │ UPDATE │  5. Chamber Parameters
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  update_all()                          │
          │  - Updates pressure gauges             │
          │  - Updates target values display       │
          │  - Updates chamber enabled/disabled    │
          │  - Refreshes timeline                  │
          │  - Updates button states               │
          └────────────┬───────────────────────────┘
                       │
                   ┌───┴────┐
                   │ FINAL  │  6. Ready to Test
                   └───┬────┘
                       │
          ┌────────────▼───────────────────────────┐
          │  UI State: READY                       │
          │  - Start button: ENABLED ✅            │
          │  - Reference loaded: ✅                │
          │  - Counter validated: ✅               │
          │  - Parameters set: ✅                  │
          │                                        │
          │  → Operator can now START TEST         │
          └────────────────────────────────────────┘
```

---

## BARCODE FORMAT

### Format Specification

**Pattern:** `RRRRCCCC` (9 characters, NO DASH)

- **RRRR** = Reference ID (4 alphanumeric characters)
- **CCCCC** = Counter (5 digits, zero-padded)

### Examples

| Barcode | Reference | Counter | Interpretation |
|---------|-----------|---------|----------------|
| `EB3400150` | `EB34` | `00150` | Reference EB34, counter 150 |
| `XY1200001` | `XY12` | `00001` | Reference XY12, counter 1 |
| `AB9999999` | `AB99` | `99999` | Reference AB99, counter 99999 (max) |

### Validation Regex

```python
BARCODE_PATTERN = re.compile(r'^([A-Z0-9]{4})(\d{5})$')
```

### First Scan Initialization

**Important:** When the counter database is at 0 (fresh install or after reset), the first scan **initializes** both the counter AND reference rather than validating them.

- ✅ **Initializes**: Counter value from scanned barcode
- ✅ **Initializes**: Reference ID from scanned barcode
- ✅ **Allows**: System deployment mid-production
- ✅ **Allows**: Continuing after database reset
- ✅ **Example**: First scan `EB3400150` → Counter=150, Reference=EB34

After initialization, normal +1 sequence validation applies.

---

## STEP-BY-STEP FLOW

### Phase 1: Barcode Scan (UI Layer)

**File:** `ui/tab_main.py`

```python
def handle_barcode_scan(self, event=None):
    """Handle barcode scanner input with counter validation for Sequential mode."""
    # Step 1: Get current test mode
    test_mode = self.settings_manager.get_setting('test_mode', "reference")
    
    # Step 2: Route based on mode
    if test_mode == "sequential":
        # Use counter validation for Sequential mode
        handle_barcode_scan_with_counter(self, event)
    else:
        # Simple barcode handling for Reference mode (no validation)
        # ... (legacy code path)
```

**What happens:**
1. User scans barcode → barcode scanner types digits + Enter
2. Enter key triggers `handle_barcode_scan()` event
3. Method checks test mode from settings
4. Routes to appropriate handler based on mode

---

### Phase 2: Counter Validation (Business Logic)

**File:** `ui/main_tab_counter_integration.py`

```python
def handle_barcode_scan_with_counter(main_tab_instance, event=None):
    """Enhanced barcode scan handler with counter validation."""
    
    # Step 1: Get barcode from UI
    barcode = main_tab_instance.barcode_var.get().strip()
    if not barcode:
        return
    
    # Step 2: Get current user info
    role_manager = get_role_manager()
    user_id = role_manager.current_user_id
    username = role_manager.current_user
    
    # Step 3: Validate barcode with counter system
    validation_result = main_tab_instance.test_manager.validate_barcode(
        barcode, user_id, username
    )
    
    # Step 4: Handle result
    if validation_result['valid']:
        _load_reference_after_validation(main_tab_instance, validation_result)
    else:
        _handle_validation_error(main_tab_instance, validation_result, ...)
```

**File:** `core/test_manager.py`

```python
def validate_barcode(self, barcode: str, user_id: str, username: str) -> Dict:
    """Validate barcode based on current test mode."""
    
    # Get test mode
    from multi_chamber_test.core.test_mode_manager import get_test_mode_manager
    mode_manager = get_test_mode_manager()
    
    # Route based on mode
    if mode_manager.is_sequential_mode():
        # FULL counter validation
        return self.counter_manager.validate_scan(barcode, user_id, username)
    elif mode_manager.is_reference_mode():
        # SIMPLE extraction (no validation)
        reference_id = barcode[0:4]
        return {'valid': True, 'reference_id': reference_id, ...}
    else:
        # Manual mode (shouldn't reach here)
        return {'valid': True, 'message': 'Manual mode'}
```

**File:** `core/global_counter_manager.py`

```python
def validate_scan(self, barcode: str, user_id: str, username: str) -> Dict:
    """Validate a barcode scan (main entry point)."""
    
    with self._lock:  # Thread-safe
        # Step 1: Format validation
        is_valid, reference_id, counter_value = self.validate_barcode_format(barcode)
        
        # Step 2: Duplicate check
        self.check_duplicate(barcode)
        
        # Step 3: Get current state
        state = self.db.get_counter_state()
        current_counter = state['current_counter']
        version = state['version']
        
        # Step 4: Sequence validation
        self.validate_sequence(counter_value, current_counter)
        # Expected: current_counter + 1
        # Scanned: counter_value
        # Must match or raise CounterValidationError
        
        # Step 5: Update counter (optimistic locking)
        self.db.update_counter(counter_value, version)
        
        # Step 6: Record scan history
        self.db.record_scan(barcode, reference_id, counter_value, 
                           user_id, username, datetime.now())
        
        # Return success
        return {
            'valid': True,
            'barcode': barcode,
            'reference_id': reference_id,
            'counter_value': counter_value,
            'previous_counter': current_counter,
            'message': 'Validation successful'
        }
```

**Key Validations:**

1. **Format Check**
   ```python
   BARCODE_PATTERN = re.compile(r'^([A-Z0-9]{4})(\d{5})$')
   match = BARCODE_PATTERN.match(barcode)
   if not match:
       raise CounterValidationError(ValidationResult.INVALID_FORMAT, ...)
   ```

2. **Duplicate Check**
   ```python
   previous_scan = self.db.get_scan_by_barcode(barcode)
   if previous_scan:
       raise CounterValidationError(ValidationResult.DUPLICATE, ...)
   ```

3. **Sequence Check**
   ```python
   # Special case: First scan ever (counter = 0)
   # Initialize from scanned barcode instead of forcing 00001
   if current_counter == 0:
       logger.info(f"First scan - initializing counter from {scanned_counter:05d}")
       return True
   
   # Normal sequence validation
   expected_counter = current_counter + 1
   if counter_value != expected_counter:
       raise CounterValidationError(ValidationResult.SEQUENCE_ERROR, ...)
   ```

4. **Counter Update (Optimistic Locking)**
   ```python
   success = self.db.update_counter(counter_value, version)
   if not success:
       # Version mismatch - retry
       continue
   ```

---

### Phase 3: Reference Loading (Database Layer)

**File:** `ui/main_tab_counter_integration.py`

```python
def _load_reference_after_validation(main_tab_instance, validation_result):
    """Load reference after successful barcode validation."""
    
    barcode = validation_result['barcode']
    reference_id = validation_result.get('reference_id')
    counter_value = validation_result.get('counter_value')
    
    # Load reference from database
    success = main_tab_instance.test_manager.set_test_mode(
        "reference", 
        reference=reference_id, 
        barcode=barcode
    )
    
    if success:
        # Store counter info in test manager
        main_tab_instance.test_manager.current_barcode = barcode
        main_tab_instance.test_manager.current_counter = counter_value
        
        # Update UI (see Phase 4)
        ...
```

**File:** `core/test_manager.py`

```python
def set_test_mode(self, mode: str, reference: str = None, barcode: str = None) -> bool:
    """Set test mode and load reference if needed."""
    
    if mode == "reference":
        # Load reference from database
        ref_data = self.reference_db.load_reference(reference)
        
        if not ref_data:
            self.logger.error(f"Reference not found: {reference}")
            return False
        
        # Apply reference parameters to test manager
        self.current_reference = reference
        self.test_duration = ref_data.get('test_duration', 300)
        
        # Apply chamber-specific parameters
        chamber_data = ref_data.get('chambers', [])
        for i, chamber in enumerate(chamber_data):
            if i < len(self.chamber_states):
                self.chamber_states[i].enabled = chamber.get('enabled', True)
                self.chamber_states[i].pressure_target = chamber.get('pressure_target', 150.0)
                self.chamber_states[i].pressure_threshold = chamber.get('pressure_threshold', 148.0)
                self.chamber_states[i].pressure_tolerance = chamber.get('pressure_tolerance', 2.0)
        
        self.logger.info(f"Reference {reference} loaded successfully")
        return True
```

**Reference Data Structure:**

```python
{
    'barcode': 'EB34',
    'name': 'Product XYZ Leak Test',
    'description': 'Standard leak test for product XYZ',
    'test_duration': 300,  # seconds
    'chambers': [
        {
            'chamber_number': 1,
            'enabled': True,
            'pressure_target': 150.0,      # mbar
            'pressure_threshold': 148.0,   # mbar
            'pressure_tolerance': 2.0      # mbar
        },
        {
            'chamber_number': 2,
            'enabled': True,
            'pressure_target': 150.0,
            'pressure_threshold': 148.0,
            'pressure_tolerance': 2.0
        },
        {
            'chamber_number': 3,
            'enabled': False,
            'pressure_target': 0.0,
            'pressure_threshold': 0.0,
            'pressure_tolerance': 0.0
        }
    ],
    'created_by': 'admin',
    'created_at': '2025-10-15 09:30:00',
    'updated_at': '2025-10-20 14:15:00'
}
```

---

### Phase 4: UI Reaction (View Layer)

**File:** `ui/main_tab_counter_integration.py`

```python
def _load_reference_after_validation(main_tab_instance, validation_result):
    """Load reference and update UI."""
    
    # ... (reference loading code from Phase 3)
    
    if success:
        # ===== UI UPDATE 1: Reference Display =====
        main_tab_instance.current_reference.set(f"Current: {reference_id}")
        
        # ===== UI UPDATE 2: Clear Barcode Field =====
        main_tab_instance.barcode_var.set("")
        
        # ===== UI UPDATE 3: Status Message =====
        override_indicator = " [OVERRIDE]" if validation_result.get('override_applied') else ""
        status_msg = f"✓ Barcode {barcode} validated{override_indicator}"
        main_tab_instance.update_status("IDLE", status_msg)
        
        # ===== UI UPDATE 4: Counter Status =====
        _update_counter_status_display(main_tab_instance, counter_value, reference_id)
        
        # ===== UI UPDATE 5: All UI Elements =====
        main_tab_instance.update_all()
```

**UI Elements Updated:**

#### 1. Reference Display
```python
current_reference.set(f"Current: {reference_id}")
```
- **Location:** Top of main tab, reference section
- **Before:** "No reference loaded" or previous reference
- **After:** "Current: EB34"

#### 2. Barcode Entry Field
```python
barcode_var.set("")
```
- **Location:** Barcode input field
- **Before:** "EB3400150" (user input)
- **After:** "" (cleared for next scan)

#### 3. Status Bar
```python
update_status("IDLE", "✓ Barcode EB3400150 validated")
```
- **Location:** Top status bar
- **Background:** Green (success color)
- **Text:** Success message with checkmark
- **Override indicator:** Shows "[OVERRIDE]" if quality override was used

#### 4. Counter Status Display
```python
_update_counter_status_display(main_tab_instance, counter_value, reference_id)
```
- **Location:** Below status bar
- **Display:** "Counter: 00150 | Reference: EB34 | Scans Today: 42"
- **Updates:** Real-time counter and statistics

#### 5. Chamber Gauges
```python
update_all()
```
- **Location:** Main gauge area
- **Updates:**
  - Pressure target values
  - Pressure threshold lines
  - Enabled/disabled state
  - Gauge colors and labels

#### 6. Timeline Display
- **Updates:** Test duration from reference
- **Shows:** Expected test phases and timing

#### 7. Control Buttons
- **Start Button:** Enabled (ready to test)
- **Stop Button:** Disabled
- **State:** Ready for test execution

---

## REFERENCE LOADING PROCESS

### Database Query

**File:** `database/reference_db.py` or `database/adapters.py`

```python
def load_reference(self, barcode: str) -> Optional[Dict[str, Any]]:
    """Load reference data from database."""
    
    conn = sqlite3.connect(self.db_path)
    cursor = conn.cursor()
    
    # Query reference
    cursor.execute("""
        SELECT 
            barcode, name, description, test_duration,
            created_by, created_at, updated_at
        FROM references
        WHERE barcode = ?
    """, (barcode,))
    
    row = cursor.fetchone()
    if not row:
        return None
    
    # Query chambers
    cursor.execute("""
        SELECT 
            chamber_number, enabled, pressure_target,
            pressure_threshold, pressure_tolerance
        FROM reference_chambers
        WHERE reference_barcode = ?
        ORDER BY chamber_number
    """, (barcode,))
    
    chambers = []
    for chamber_row in cursor.fetchall():
        chambers.append({
            'chamber_number': chamber_row[0],
            'enabled': bool(chamber_row[1]),
            'pressure_target': chamber_row[2],
            'pressure_threshold': chamber_row[3],
            'pressure_tolerance': chamber_row[4]
        })
    
    conn.close()
    
    return {
        'barcode': row[0],
        'name': row[1],
        'description': row[2],
        'test_duration': row[3],
        'created_by': row[4],
        'created_at': row[5],
        'updated_at': row[6],
        'chambers': chambers
    }
```

### Parameter Application

**File:** `core/test_manager.py`

```python
# Global parameters
self.current_reference = reference_id
self.test_duration = ref_data.get('test_duration', 300)

# Chamber-specific parameters
chamber_data = ref_data.get('chambers', [])
for i, chamber in enumerate(chamber_data):
    if i < len(self.chamber_states):
        # Apply each chamber's settings
        self.chamber_states[i].enabled = chamber.get('enabled', True)
        self.chamber_states[i].pressure_target = chamber.get('pressure_target', 150.0)
        self.chamber_states[i].pressure_threshold = chamber.get('pressure_threshold', 148.0)
        self.chamber_states[i].pressure_tolerance = chamber.get('pressure_tolerance', 2.0)
```

### State Management

After reference loading, TestManager state:

```python
TestManager:
  test_mode = "reference"
  current_reference = "EB34"
  current_barcode = "EB3400150"
  current_counter = 150
  test_duration = 300
  
  chamber_states[0]:
    enabled = True
    pressure_target = 150.0
    pressure_threshold = 148.0
    pressure_tolerance = 2.0
  
  chamber_states[1]:
    enabled = True
    pressure_target = 150.0
    pressure_threshold = 148.0
    pressure_tolerance = 2.0
  
  chamber_states[2]:
    enabled = False
    pressure_target = 0.0
    pressure_threshold = 0.0
    pressure_tolerance = 0.0
```

---

## UI REACTION FLOW

### Visual State Changes

#### Before Scan
```
┌─────────────────────────────────────────────────────┐
│ Status: IDLE                                        │
│ No barcode scanned                                  │
├─────────────────────────────────────────────────────┤
│ Counter: ----- | Reference: ---- | Scans Today: 41 │
├─────────────────────────────────────────────────────┤
│ Reference: No reference loaded                      │
│ Barcode: [_________________] (scan here)            │
├─────────────────────────────────────────────────────┤
│                  CHAMBERS                           │
│  CH1: ---    CH2: ---    CH3: ---                   │
├─────────────────────────────────────────────────────┤
│ [Start Test] (DISABLED)  [Stop Test] (DISABLED)    │
└─────────────────────────────────────────────────────┘
```

#### During Validation (< 100ms)
```
┌─────────────────────────────────────────────────────┐
│ Status: Validating barcode...                       │
│ Please wait                                         │
├─────────────────────────────────────────────────────┤
│ Counter: ----- | Reference: ---- | Scans Today: 41 │
├─────────────────────────────────────────────────────┤
│ Reference: No reference loaded                      │
│ Barcode: [EB3400150_______] (validating...)         │
├─────────────────────────────────────────────────────┤
│                  CHAMBERS                           │
│  CH1: ---    CH2: ---    CH3: ---                   │
├─────────────────────────────────────────────────────┤
│ [Start Test] (DISABLED)  [Stop Test] (DISABLED)    │
└─────────────────────────────────────────────────────┘
```

#### After Successful Validation & Reference Load
```
┌─────────────────────────────────────────────────────┐
│ Status: ✓ Barcode EB3400150 validated              │
│ Ready to test                          [GREEN BG]   │
├─────────────────────────────────────────────────────┤
│ Counter: 00150 | Reference: EB34 | Scans Today: 42 │
├─────────────────────────────────────────────────────┤
│ Reference: Current: EB34                            │
│ Barcode: [_________________] (ready for next)       │
├─────────────────────────────────────────────────────┤
│                  CHAMBERS                           │
│  CH1: 150.0 mbar  CH2: 150.0 mbar  CH3: DISABLED   │
│  [====|====]      [====|====]      [XXXXXXXXXX]     │
├─────────────────────────────────────────────────────┤
│ [Start Test] (ENABLED ✅) [Stop Test] (DISABLED)   │
└─────────────────────────────────────────────────────┘
```

### Update Sequence Timing

1. **Barcode Scan** (instant)
2. **Counter Validation** (~50-100ms)
   - Format check: ~1ms
   - Duplicate check: ~10-20ms
   - Sequence check: ~1ms
   - Database update: ~20-30ms
   - History record: ~10-20ms
3. **Reference Loading** (~50-100ms)
   - Database query: ~30-50ms
   - Parameter application: ~10ms
   - State update: ~10ms
4. **UI Update** (~50ms)
   - Reference display: instant
   - Status update: instant
   - Counter display: instant
   - Gauge updates: ~20ms
   - Timeline update: ~20ms

**Total Time:** ~150-250ms from scan to ready

---

## CODE IMPLEMENTATION

### Key Files

#### 1. Main Tab UI Handler
**File:** `ui/tab_main.py`
- `handle_barcode_scan()` - Entry point
- `update_all()` - UI refresh
- `update_status()` - Status bar update

#### 2. Counter Integration
**File:** `ui/main_tab_counter_integration.py`
- `handle_barcode_scan_with_counter()` - Sequential mode handler
- `_load_reference_after_validation()` - Reference loading
- `_update_counter_status_display()` - Counter UI update
- `_handle_validation_error()` - Error handling

#### 3. Test Manager
**File:** `core/test_manager.py`
- `validate_barcode()` - Mode-aware validation router
- `set_test_mode()` - Reference loading
- Chamber state management

#### 4. Counter Manager
**File:** `core/global_counter_manager.py`
- `validate_scan()` - Main validation logic
- `validate_barcode_format()` - Format check
- `check_duplicate()` - Duplicate detection
- `validate_sequence()` - Sequence enforcement
- Database operations

#### 5. Test Mode Manager
**File:** `core/test_mode_manager.py`
- `get_mode()` - Current mode detection
- `is_sequential_mode()` - Mode checking
- Feature flags

#### 6. Reference Database
**File:** `database/reference_db.py` or `database/adapters.py`
- `load_reference()` - Database query
- Reference data structure

### Code Snippets

#### Sequential Mode Detection
```python
# In ui/tab_main.py
def handle_barcode_scan(self, event=None):
    test_mode = self.settings_manager.get_setting('test_mode', "reference")
    
    if test_mode == "sequential":
        handle_barcode_scan_with_counter(self, event)
    else:
        # Legacy reference mode
        ...
```

#### Counter Validation
```python
# In core/test_manager.py
def validate_barcode(self, barcode: str, user_id: str, username: str) -> Dict:
    from multi_chamber_test.core.test_mode_manager import get_test_mode_manager
    mode_manager = get_test_mode_manager()
    
    if mode_manager.is_sequential_mode():
        return self.counter_manager.validate_scan(barcode, user_id, username)
    elif mode_manager.is_reference_mode():
        reference_id = barcode[0:4]
        return {'valid': True, 'reference_id': reference_id, ...}
    else:
        return {'valid': True, 'message': 'Manual mode'}
```

#### Reference Loading
```python
# In core/test_manager.py
def set_test_mode(self, mode: str, reference: str = None, barcode: str = None) -> bool:
    if mode == "reference":
        ref_data = self.reference_db.load_reference(reference)
        if not ref_data:
            return False
        
        self.current_reference = reference
        self.test_duration = ref_data.get('test_duration', 300)
        
        for i, chamber in enumerate(ref_data.get('chambers', [])):
            if i < len(self.chamber_states):
                self.chamber_states[i].enabled = chamber.get('enabled', True)
                self.chamber_states[i].pressure_target = chamber.get('pressure_target', 150.0)
                # ... other parameters
        
        return True
```

#### UI Update
```python
# In ui/main_tab_counter_integration.py
def _load_reference_after_validation(main_tab_instance, validation_result):
    if success:
        # Update reference display
        main_tab_instance.current_reference.set(f"Current: {reference_id}")
        
        # Clear barcode field
        main_tab_instance.barcode_var.set("")
        
        # Update status
        status_msg = f"✓ Barcode {barcode} validated"
        main_tab_instance.update_status("IDLE", status_msg)
        
        # Update counter display
        _update_counter_status_display(main_tab_instance, counter_value, reference_id)
        
        # Refresh all UI
        main_tab_instance.update_all()
```

---

## ERROR HANDLING

### Error Types in Sequential Mode

#### 1. Format Error
**Cause:** Barcode doesn't match pattern `^([A-Z0-9]{4})(\d{5})$`

**Examples:**
- `EB34-00150` (contains dash)
- `EB34150` (only 7 characters)
- `EB3400150A` (contains letter in counter)

**UI Reaction:**
```
┌─────────────────────────────────────────────────────┐
│ Status: ❌ Invalid barcode format                   │
│ Expected: 9 characters (RRRRCCCC)       [RED BG]    │
├─────────────────────────────────────────────────────┤
│ Barcode: [_________________] (cleared)              │
└─────────────────────────────────────────────────────┘

[Error Dialog]
┌───────────────────────────────────────┐
│ Invalid Barcode Format                │
├───────────────────────────────────────┤
│ Barcode must be 9 characters:         │
│ - 4 alphanumeric (reference)          │
│ - 5 digits (counter)                  │
│                                       │
│ Example: EB3400150                    │
│                                       │
│ [OK]                                  │
└───────────────────────────────────────┘
```

#### 2. Duplicate Error
**Cause:** Barcode was already scanned before

**UI Reaction:**
```
┌─────────────────────────────────────────────────────┐
│ Status: ❌ Duplicate barcode                        │
│ Already scanned: 2025-10-31 09:15:30    [RED BG]   │
├─────────────────────────────────────────────────────┤
│ Barcode: [_________________] (cleared)              │
└─────────────────────────────────────────────────────┘

[Error Dialog]
┌───────────────────────────────────────┐
│ Duplicate Barcode                     │
├───────────────────────────────────────┤
│ Barcode EB3400150 was already scanned │
│                                       │
│ Previous scan:                        │
│ • Date: 2025-10-31 09:15:30           │
│ • User: operator_john                 │
│ • Result: PASS                        │
│                                       │
│ Contact Quality to use override.      │
│                                       │
│ [OK]                                  │
└───────────────────────────────────────┘
```

#### 3. Sequence Error
**Cause:** Scanned counter doesn't match expected (current + 1)

**UI Reaction:**
```
┌─────────────────────────────────────────────────────┐
│ Status: ❌ Counter sequence error                   │
│ Expected: 00150, Scanned: 00152         [RED BG]   │
├─────────────────────────────────────────────────────┤
│ Barcode: [_________________] (cleared)              │
└─────────────────────────────────────────────────────┘

[Error Dialog - For Operators]
┌───────────────────────────────────────┐
│ Counter Sequence Error                │
├───────────────────────────────────────┤
│ Expected counter: 00150               │
│ Scanned counter:  00152               │
│                                       │
│ Please scan the correct barcode.      │
│ Contact Quality if barcode is correct.│
│                                       │
│ [OK]                                  │
└───────────────────────────────────────┘

[Error Dialog - For Quality]
┌───────────────────────────────────────┐
│ Counter Sequence Error                │
├───────────────────────────────────────┤
│ Expected counter: 00150               │
│ Scanned counter:  00152               │
│                                       │
│ You can override this error.          │
│                                       │
│ [Cancel]  [Override]                  │
└───────────────────────────────────────┘
```

#### 4. System Error
**Cause:** Database error, lock timeout, etc.

**UI Reaction:**
```
┌─────────────────────────────────────────────────────┐
│ Status: ❌ System error                             │
│ Unable to validate barcode               [RED BG]   │
├─────────────────────────────────────────────────────┤
│ Barcode: [_________________] (cleared)              │
└─────────────────────────────────────────────────────┘

[Error Dialog]
┌───────────────────────────────────────┐
│ System Error                          │
├───────────────────────────────────────┤
│ Unable to validate barcode.           │
│ Please try again.                     │
│                                       │
│ If problem persists, contact IT.      │
│                                       │
│ [OK]                                  │
└───────────────────────────────────────┘
```

### Error Handling Code

```python
def _handle_validation_error(main_tab_instance, validation_result, 
                             barcode, user_id, username):
    """Handle barcode validation errors."""
    
    error_type = validation_result.get('error_type')
    error_message = validation_result.get('message', 'Validation failed')
    
    # Clear barcode field
    main_tab_instance.barcode_var.set("")
    
    # Show error status
    main_tab_instance.update_status("ERROR", f"❌ {error_message}")
    
    # Check if user can override (only for sequence errors)
    can_override = False
    if error_type == 'sequence_error':
        can_override = check_counter_override_permission()
    
    # Show appropriate dialog
    if can_override:
        _show_override_option(main_tab_instance, validation_result, ...)
    else:
        _show_validation_error_dialog(main_tab_instance, validation_result)
```

---

## OVERRIDE SYSTEM INTEGRATION

### When Override is Available

**Only for Sequence Errors** when user has Quality permission

**Not available for:**
- Format errors (invalid barcode)
- Duplicate errors (already scanned)
- System errors (database issues)

### Override Flow

```
┌────────────────────────────────────────────────────────────┐
│ SEQUENCE ERROR DETECTED                                    │
│ Expected: 00150, Scanned: 00152                            │
└───────────────────────┬────────────────────────────────────┘
                        │
                    ┌───┴────┐
                    │ CHECK  │ User Permission
                    └───┬────┘
                        │
          ┌─────────────┴─────────────┐
          │                           │
    [OPERATOR]                  [QUALITY]
     No Override               Can Override
          │                           │
          ▼                           ▼
┌──────────────────────┐    ┌──────────────────────┐
│ Show Error Dialog    │    │ Show Override Dialog │
│ - Contact Quality    │    │ - Select reason      │
│ [OK]                 │    │ - Authenticate       │
└──────────────────────┘    │ [Cancel] [Override]  │
                            └───────────┬──────────┘
                                        │
                            ┌───────────▼──────────┐
                            │ Quality Override     │
                            │ - Enter credentials  │
                            │ - Select reason:     │
                            │   • Missed sequence  │
                            │   • Rework           │
                            │   • Production issue │
                            │ - Add comment        │
                            └───────────┬──────────┘
                                        │
                            ┌───────────▼──────────┐
                            │ Apply Override       │
                            │ - Skip sequence check│
                            │ - Record override    │
                            │ - Load reference     │
                            └───────────┬──────────┘
                                        │
                            ┌───────────▼──────────┐
                            │ UI Update            │
                            │ - Status: Validated  │
                            │ - Show [OVERRIDE]    │
                            │ - Ready to test      │
                            └──────────────────────┘
```

### Override UI Flow

#### Step 1: Override Dialog
```
┌─────────────────────────────────────────────────────┐
│ Quality Override Required                           │
├─────────────────────────────────────────────────────┤
│ Counter Sequence Error:                             │
│ • Expected: 00150                                   │
│ • Scanned:  00152                                   │
│                                                     │
│ Select Override Reason:                             │
│ ( ) Missed sequence                                 │
│ (•) Rework - previous part failed                   │
│ ( ) Production sequence issue                       │
│ ( ) Other (specify)                                 │
│                                                     │
│ Comment (optional):                                 │
│ ┌─────────────────────────────────────────────┐   │
│ │ Part was reworked after initial test failed │   │
│ └─────────────────────────────────────────────┘   │
│                                                     │
│ Quality Authentication Required:                    │
│ Username: [quality_sarah____]                       │
│ Password: [****************]                        │
│                                                     │
│ [Cancel]                         [Apply Override]   │
└─────────────────────────────────────────────────────┘
```

#### Step 2: Override Success
```
┌─────────────────────────────────────────────────────┐
│ Status: ✓ Barcode EB3400152 validated [OVERRIDE]   │
│ Override applied by quality_sarah       [YELLOW BG] │
├─────────────────────────────────────────────────────┤
│ Counter: 00152 | Reference: EB34 | Scans Today: 42 │
│ ⚠️ OVERRIDE ACTIVE - Quality override applied      │
├─────────────────────────────────────────────────────┤
│ Reference: Current: EB34                            │
│ Barcode: [_________________] (ready)                │
├─────────────────────────────────────────────────────┤
│ [Start Test] (ENABLED ✅) [Stop Test] (DISABLED)   │
└─────────────────────────────────────────────────────┘
```

### Override Database Record

```python
{
    'override_id': 'OVR-20251031-0001',
    'barcode': 'EB3400152',
    'reference_id': 'EB34',
    'counter_value': 152,
    'expected_counter': 150,
    'error_type': 'sequence_error',
    'reason': 'rework',
    'comment': 'Part was reworked after initial test failed',
    'operator_user_id': 'operator_john',
    'operator_username': 'operator_john',
    'quality_user_id': 'quality_sarah',
    'quality_username': 'quality_sarah',
    'timestamp': '2025-10-31 14:25:30',
    'test_result_id': None  # Will be set after test
}
```

### Override Code

```python
def _apply_override(main_tab_instance, barcode, operator_user_id, operator_username,
                   quality_user_id, quality_username, reason, comment=None):
    """Apply quality override and load reference."""
    
    # Apply override through test manager
    override_result = main_tab_instance.test_manager.apply_override(
        barcode=barcode,
        operator_user_id=operator_user_id,
        operator_username=operator_username,
        quality_user_id=quality_user_id,
        quality_username=quality_username,
        reason=reason,
        comment=comment
    )
    
    if override_result.get('valid'):
        # Load reference with override flag
        _load_reference_after_validation(main_tab_instance, override_result)
        
        # Log override
        logger.warning(f"Override applied by {quality_username} for {barcode}: {reason}")
    else:
        messagebox.showerror("Override Failed", override_result.get('message'))
```

---

## SUMMARY

### Sequential Mode Workflow

1. **Operator scans barcode** → UI captures input
2. **System validates counter** → Checks format, duplicates, sequence
3. **Database updates counter** → Records scan history
4. **Reference loads from DB** → Applies test parameters
5. **UI updates** → Shows reference, counter, ready state
6. **Test ready** → Operator can start test

### Key Benefits

✅ **Full Traceability** - Every scan recorded with timestamp and user  
✅ **Sequence Enforcement** - Prevents skipping or repeating  
✅ **Duplicate Detection** - Prevents testing same part twice  
✅ **Quality Override** - Authorized personnel can handle exceptions  
✅ **Audit Trail** - Complete history for ISO compliance  
✅ **Fast & Reliable** - ~150-250ms from scan to ready  

### Comparison with Reference Mode

| Feature | Reference Mode | Sequential Mode |
|---------|----------------|-----------------|
| Validation Time | ~50ms | ~150-250ms |
| Counter Check | ❌ No | ✅ Yes |
| Duplicate Check | ❌ No | ✅ Yes |
| Override System | ❌ No | ✅ Yes |
| Audit Trail | Basic | Complete |
| Best For | Legacy/Testing | **Production** |

---

## FILES REFERENCE

### Core Files
- `core/test_manager.py` - Test orchestration, reference loading
- `core/global_counter_manager.py` - Counter validation engine
- `core/test_mode_manager.py` - Mode detection and configuration
- `core/quality_override_system.py` - Override handling

### UI Files
- `ui/tab_main.py` - Main testing interface
- `ui/main_tab_counter_integration.py` - Sequential mode integration
- `ui/quality_override_dialog.py` - Override UI

### Database Files
- `database/reference_db.py` - Reference storage
- `database/counter_db.py` - Counter and scan history
- `database/adapters.py` - Unified database interface

### Configuration
- `config/test_mode.json` - Mode configuration
- `config/settings.py` - System settings

---

**End of Documentation**


