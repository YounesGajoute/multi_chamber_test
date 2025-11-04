# tab_main.py UI Structure Analysis

## Overview
The MainTab class creates a comprehensive test interface with 5 main sections stacked vertically.

---

## UI Layout Hierarchy

```
MainTab (parent widget)
│
└─── main_frame (ttk.Frame - fills parent with padding)
     │
     ├─── 1. STATUS SECTION (Card.TFrame)
     │    ├─── status_container (Frame with padding=15)
     │    │    └─── status_bg_frame (Dynamic colored background)
     │    │         └─── status_label (Shows current test state)
     │    │
     │    └─── counter_status_label (For Sequential mode only)
     │
     ├─── 2. REFERENCE SECTION (Card.TFrame) **MODE-DEPENDENT**
     │    ├─── Title Label (CardTitle.TLabel)
     │    ├─── Description Label (CardText.TLabel)
     │    │
     │    ├─── [REFERENCE/SEQUENTIAL MODE CONTENT]
     │    │    ├─── scanner_row (Frame)
     │    │    │    ├─── "Scan Barcode:" Label
     │    │    │    └─── barcode_entry (Entry field with focus)
     │    │    │
     │    │    └─── reference_row (Frame)
     │    │         ├─── "Current Reference:" Label
     │    │         └─── ref_value_label (Shows loaded reference)
     │    │
     │    └─── [MANUAL MODE CONTENT]
     │         └─── "Using chamber parameters from settings." Label
     │
     ├─── 3. CHAMBER GAUGES SECTION (Card.TFrame)
     │    └─── gauges_frame (Frame with padding=15, 3 equal columns)
     │         ├─── Chamber 1 (column 0)
     │         │    └─── gauge_canvas (Enhanced pressure gauge)
     │         │
     │         ├─── Chamber 2 (column 1)
     │         │    └─── gauge_canvas (Enhanced pressure gauge)
     │         │
     │         └─── Chamber 3 (column 2)
     │              └─── gauge_canvas (Enhanced pressure gauge)
     │
     ├─── 4. TIMELINE SECTION (Card.TFrame)
     │    ├─── "Leak Test Progress" Title
     │    └─── timeline_canvas (Progress bar with time labels)
     │
     └─── 5. CONTROL BUTTONS SECTION (Card.TFrame)
          └─── button_container (Frame with padding=15)
               ├─── start_button (Action.TButton)
               └─── stop_button (Warning.TButton)
```

---

## Section Details

### 1. STATUS SECTION
**Purpose:** Display current test status with color-coded background

**Components:**
- `status_bg_frame`: Dynamic frame with color changes based on state
- `status_label`: Text showing current operation (e.g., "System Idle", "Filling chambers...")
- `counter_status_label`: Extra label for Sequential mode counter info

**Color Coding:**
- IDLE: Gray background (`StatusBg.TFrame`)
- FILLING/REGULATING/STABILIZING/TESTING: Blue (`StatusRunning.TFrame`)
- EMPTYING: Orange/Yellow (`StatusWarning.TFrame`)
- COMPLETE: Green (`StatusSuccess.TFrame`)
- ERROR: Red (`StatusError.TFrame`)

**Key Method:** `create_status_section()` at line 263

---

### 2. REFERENCE SECTION (MODE-DEPENDENT)
**Purpose:** Input method varies by test mode (Manual/Reference/Sequential)

#### Mode: REFERENCE or SEQUENTIAL
**Layout:**
```
[Scan Barcode:]  [________________Entry Field________________]

[Current Reference:]  EB3400150
```

**Components:**
- Title: "Test Reference" (Reference) or "Sequential Scan Test" (Sequential)
- Description: Mode-specific instructions
- Barcode entry field with auto-focus
- Current reference display (shows loaded reference ID)

**Behavior:**
- Entry field binds `<Return>` key to `handle_barcode_scan()`
- Focus maintained automatically via `_maintain_barcode_focus()` (every 500ms)
- Reference mode: Full barcode = reference ID (e.g., 'EB3400150')
- Sequential mode: Barcode parsed as RRRRCCCC (EB34 + 00150)

#### Mode: MANUAL
**Layout:**
```
Test Configuration
Using chamber parameters from settings.
```

**Components:**
- Simple title and description text only
- No input fields (parameters come from Settings tab)

**Key Methods:** 
- `create_reference_section()` at line 291
- `_build_reference_content()` at line 302
- `_create_reference_mode_content()` at line 347
- `_create_manual_mode_content()` at line 408

---

### 3. CHAMBER GAUGES SECTION
**Purpose:** Real-time pressure monitoring for 3 chambers

**Layout:** 3 columns, equal width, centered

```
┌─────────────────────────────────────────────────────────┐
│     [Gauge 1]        [Gauge 2]        [Gauge 3]         │
└─────────────────────────────────────────────────────────┘
```

**Each Gauge Contains:**
- Circular dial (150° arc, 0-500 mbar range)
- Rotating pointer showing current pressure
- Digital value display in center
- Green triangle marker: Target pressure
- Red triangle marker: Threshold (minimum acceptable)
- Light green arc: Tolerance zone (target ± tolerance)
- Scale markers every 100 mbar
- "mbar" unit label

**Gauge States:**
- **Normal:** White background, blue pointer
- **Disabled:** Gray background, "Disabled" text, no markers
- **Failed:** Light red background, red pointer, "FAILED" text, red border

**Dynamic Updates:**
- Pressure values update every 100ms via `update_pressure_gauges()`
- Pointer rotates smoothly with pressure changes
- Digital value shows integer rounded pressure

**Key Methods:**
- `create_chamber_gauges()` at line 619
- `initialize_enhanced_pressure_gauge()` at line 807
- `update_gauge_display()` at line 1012

---

### 4. TIMELINE SECTION
**Purpose:** Visual progress bar for leak test phase

**Layout:**
```
Leak Test Progress
[████████████░░░░░░░░░░░░░░░░░░░░]
0:00                           5:00
```

**Components:**
- Title: "Leak Test Progress"
- Horizontal progress bar (gray background, blue fill)
- Start time label: "0:00"
- End time label: Test duration (e.g., "5:00")

**Behavior:**
- Only shows progress during TESTING phase
- Cleared (empty) during other phases (filling, stabilizing, etc.)
- Progress calculated as: `current_time / total_time`

**Key Methods:**
- `create_timeline()` at line 674
- `draw_simplified_timeline()` at line 1070
- `update_progress()` at line 1140

---

### 5. CONTROL BUTTONS SECTION
**Purpose:** Start and stop test operations

**Layout:**
```
[  Start Test  ]  [  Stop Test  ]
```

**Components:**
- **Start Test** button:
  - Green background (Action.TButton)
  - Validates mode requirements before starting
  - Disabled during test
  
- **Stop Test** button:
  - Red background (Warning.TButton)
  - Initially disabled
  - Enabled during test

**Button State Logic:**
- IDLE/COMPLETE/ERROR states: Start enabled, Stop disabled
- FILLING/TESTING/etc. states: Start disabled, Stop enabled

**Key Methods:**
- `create_control_buttons()` at line 702
- `start_test()` at line 1160
- `stop_test()` at line 1203

---

## UI Styling System

### TTK Style Classes
All components use predefined TTK styles configured in `_setup_styles()`:

**Frame Styles:**
- `Card.TFrame`: Main container cards with border
- `StatusBg.TFrame`: Gray background (idle)
- `StatusRunning.TFrame`: Blue background (running)
- `StatusWarning.TFrame`: Yellow/Orange background (warning)
- `StatusSuccess.TFrame`: Green background (success)
- `StatusError.TFrame`: Red background (error)

**Label Styles:**
- `CardTitle.TLabel`: Section headers (blue, larger font)
- `CardText.TLabel`: Regular text (standard size)
- `Status.TLabel`: Status messages (matches background style)
- `GaugeTitle.TLabel`: Chamber gauge titles
- `Value.TLabel`: Numeric values (blue, larger font)

**Button Styles:**
- `Action.TButton`: Primary actions (blue)
- `Warning.TButton`: Destructive actions (red)

**Colors from UI_COLORS constant:**
- PRIMARY: Blue (#1976D2)
- SECONDARY: White (#FFFFFF)
- SUCCESS: Green (#4CAF50)
- WARNING: Orange/Yellow (#FF9800)
- ERROR: Red (#F44336)
- BACKGROUND: Light gray (#F5F5F5)
- BORDER: Medium gray (#BDBDBD)
- TEXT_PRIMARY: Dark gray (#212121)
- TEXT_SECONDARY: Medium gray (#757575)

---

## Three Test Modes Explained

### 1. MANUAL MODE
**Use Case:** Testing without barcode/reference (development, debugging)

**UI Changes:**
- Reference section shows: "Using chamber parameters from settings."
- No barcode entry field
- Test parameters loaded from Settings tab
- Can start test immediately

**Test Manager:** Uses `set_test_mode("manual")` with settings values

---

### 2. REFERENCE MODE (Legacy)
**Use Case:** Load test parameters from database using reference ID

**UI Changes:**
- Reference section shows barcode scanner input
- Description: "Scan any barcode to load test parameters. Full barcode = Reference ID"
- Displays current loaded reference

**Barcode Handling:**
- Full scanned barcode = Reference ID (no parsing)
- Example: Scan 'EB3400150' → lookup 'EB3400150' in database
- No counter validation or sequence checking

**Test Manager:** Uses `set_test_mode("reference", reference=barcode)`

---

### 3. SEQUENTIAL MODE (Production)
**Use Case:** Production testing with counter validation and traceability

**UI Changes:**
- Reference section shows barcode scanner input
- Description: "Scan 9-char barcode (RRRRCCCC format)"
- Counter status label shows validation state
- Displays parsed reference and counter

**Barcode Handling:**
- 9-character format: RRRRCCCC (no dash)
- Example: 'EB3400150' → EB34 (reference) + 00150 (counter)
- Counter validation: sequence checking, duplicate detection
- Quality override available for failures

**Counter Status Label:**
Shows validation results:
- "Counter OK: 00151 (Expected: 00151)" - Green
- "Counter ERROR: ..." - Red
- "Duplicate Barcode: ..." - Yellow

**Test Manager:** Uses `set_test_mode("sequential", ...)` with counter validation

---

## Dynamic Behavior

### Auto-Focus Maintenance
**Method:** `_maintain_barcode_focus()` at line 1253

**Behavior:**
- Runs every 500ms when in Reference/Sequential mode
- Restores focus to barcode entry if lost
- Handles dialog boxes gracefully (catches KeyError, TclError)

**Purpose:** Ensures barcode scanner input always works

---

### State Change Handling
**Method:** `_handle_state_change()` at line 732

**Triggers:**
- When `test_state` StringVar changes
- Called automatically via trace_add callback

**Actions:**
1. Updates status label text
2. Changes status background color
3. Updates button states (enable/disable)
4. Sets `test_running` flag
5. Schedules failure highlighting reset (after 3s)

---

### Settings Observer Pattern
**Method:** `on_setting_changed()` at line 1410

**Monitored Settings:**
- `test_mode`: Triggers complete UI rebuild
- `chamber_*`: Updates chamber displays
- `test_duration`: Updates timeline

**Actions on Mode Change:**
1. Logs mode transition
2. Synchronizes test_manager mode
3. Rebuilds reference section (`_rebuild_reference_section()`)
4. Updates all displays
5. Shows status message
6. Handles errors with recovery attempt

---

### Reference Section Rebuild
**Method:** `_rebuild_reference_section()` at line 1337

**Triggered by:**
- Test mode changes in Settings tab
- Tab selection (if mode mismatch detected)

**Process:**
1. Stores current reference value
2. Destroys existing ref_frame
3. Creates new ref_frame
4. Packs after status section (stable positioning)
5. Builds mode-appropriate content
6. Restores focus (if applicable)

**Critical:** Uses stable positioning (always after status section)

---

### Pressure Gauge Updates
**Method:** `update_pressure_gauges()` at line 1321

**Schedule:** Every 100ms (10 Hz update rate)

**Process:**
1. Iterates through 3 chambers
2. Checks if chamber is enabled
3. Gets current_pressure from chamber_state
4. Calls `update_gauge_display()` with pressure value
5. Schedules next update

**Performance:** Only dynamic elements redrawn (pointer + digital value)

---

## Canvas Drawing Details

### Enhanced Pressure Gauge
**Canvas Elements Tagged as "static" (drawn once):**
- Background circle
- Scale arc (outer ring)
- Scale markers (tick marks)
- Scale labels (0, 100, 200, 300, 400, 500)
- Tolerance zone (light green arc)
- Target marker (green triangle)
- Threshold marker (red triangle)
- Pivot circle (center dot)
- Unit text ("mbar")

**Canvas Elements Tagged as "dynamic" (redrawn frequently):**
- Pointer line (rotates with pressure)
- Digital pressure value (updates with pressure)

**Optimization:** 
- Static elements drawn once in `initialize_enhanced_pressure_gauge()`
- Only dynamic elements cleared/redrawn in `update_gauge_display()`
- Reduces CPU usage and prevents flickering

---

### Timeline Canvas
**Elements:**
- Background rectangle (gray, full width)
- Progress rectangle (blue, partial width based on progress)
- Start time text ("0:00")
- End time text (test duration, e.g., "5:00")

**Update Behavior:**
- Entire canvas cleared and redrawn on each update
- Only updates during TESTING phase
- Shows 0 progress during other phases

---

## Layout Management

### Packing Order (Top to Bottom)
1. Status section (fixed height)
2. Reference section (mode-dependent height)
3. Chamber gauges (expand=True - takes remaining space)
4. Timeline (fixed height)
5. Control buttons (fixed height)

### Grid Layout (Gauges Only)
- 3 columns, equal weight (1:1:1)
- Single row
- Padding between columns: 10px
- Chambers stretched to fill: sticky='nsew'

---

## Space Optimization
**Methods:** 
- `_calculate_available_height()` at line 560
- `_ensure_reference_frame_visibility()` at line 579
- `_apply_space_optimization()` at line 597

**Triggers:** When content height exceeds screen height

**Actions:**
1. Reduces reference frame padding
2. Shrinks gauge sizes (down to min 100px)
3. Reduces timeline height (down to min 30px)

**Purpose:** Fit UI on smaller screens (e.g., 7" touchscreen)

---

## Error Handling & Visual Feedback

### Chamber Failure Highlighting
**When:** Test completes with chamber failure

**Visual Changes:**
1. Gauge background turns light red (#FFEBEE)
2. Gauge border turns red (ERROR color)
3. Border width increases to 3px
4. "FAILED" text shown above gauge
5. All gauge elements turn red (scale, pointer, labels)

**Duration:** 3 seconds, then auto-resets

**Methods:**
- `show_test_results()` at line 1211 (sets failure state)
- `_reset_chamber_failure_highlighting()` at line 1229 (clears after 3s)

---

## Key Data Flow

### Test Start Flow
1. User clicks "Start Test" button
2. `start_test()` validates mode requirements
3. Checks test_mode from settings
4. Reference/Sequential: Requires valid reference loaded
5. Manual: Can start immediately
6. Calls `test_manager.start_test()`
7. Updates UI state to "FILLING"
8. Disables Start button, enables Stop button

### Barcode Scan Flow
1. User scans barcode (or types + Enter)
2. `handle_barcode_scan()` triggered by <Return> event
3. Gets current test_mode from settings
4. **Sequential mode:** Calls `handle_barcode_scan_with_counter()` (counter validation)
5. **Reference mode:** Calls `test_manager.set_test_mode("reference", reference=barcode)`
6. Updates `current_reference` display
7. Clears barcode entry field
8. Shows status message (success or error)
9. Updates all UI elements

### Pressure Update Flow
1. Test manager updates `chamber_state.current_pressure`
2. `update_pressure_gauges()` runs every 100ms
3. Gets pressure from chamber_state
4. Calls `update_gauge_display()` for each chamber
5. Clears "dynamic" canvas elements
6. Redraws pointer at new angle
7. Redraws digital pressure value

---

## Initialization Sequence

**Constructor `__init__()` at line 70:**

1. Setup logger
2. Store parent, test_manager, settings_manager
3. Register as settings observer
4. Initialize counter_status_label reference
5. Store UI_COLORS
6. Initialize state variables (test_running, test_state)
7. **Initialize core variables (barcode_var, current_reference)** - Always, regardless of mode
8. Get current test mode
9. Setup variable traces (state change detection)
10. Setup TTK styles
11. Create main_frame
12. Create UI sections (in order):
    - Status section
    - Reference section
    - Chamber gauges
    - Timeline
    - Control buttons
13. Register callbacks with test_manager
14. Initialize UI with current state (`update_all()`)
15. Start UI update loop (`_start_ui_updates()`)

**Key Fix (Line 99-102):**
```python
# FIXED: Always initialize core variables regardless of test mode
# These variables are needed by various methods regardless of the current mode
self.current_reference = tk.StringVar(value="")
self.barcode_var = tk.StringVar()
```

This prevents AttributeError when switching between modes.

---

## Tab Lifecycle Methods

### `on_tab_selected()` at line 1482
**Called when:** User switches to Main tab

**Actions:**
1. Update all displays
2. Check if test mode sync needed
3. Rebuild reference section if mode mismatch
4. Restore focus to barcode entry (if Reference/Sequential mode)

### `on_tab_deselected()` at line 1506
**Called when:** User tries to leave Main tab

**Actions:**
1. Check if test is running
2. Return False to prevent tab change (if test running)
3. Return True to allow tab change (if idle)

### `cleanup()` at line 1522
**Called when:** Tab is destroyed

**Actions:**
1. Cancel scheduled UI updates (after callbacks)
2. Unregister from settings observer
3. Log cleanup completion

---

## Summary

The `tab_main.py` UI is a **5-section vertical layout** designed for:
- Clear status visibility (color-coded)
- Mode-flexible input (Manual/Reference/Sequential)
- Real-time pressure monitoring (3 gauges)
- Test progress visualization (timeline)
- Simple controls (Start/Stop)

**Key Design Principles:**
1. **Mode Flexibility:** Single UI adapts to 3 test modes
2. **Real-time Updates:** 100ms pressure refresh, state-driven updates
3. **Visual Feedback:** Color coding, failure highlighting, clear status
4. **Focus Management:** Auto-focus for barcode scanning
5. **Responsive Layout:** Space optimization for smaller screens
6. **Error Recovery:** Graceful error handling with recovery attempts

**Performance Considerations:**
- Canvas optimization (static vs dynamic elements)
- 100ms update interval (10 Hz)
- Selective redrawing (only changed elements)
- Lazy geometry calculations (on-demand)

**Accessibility:**
- Large gauge displays (default 150x150px)
- High contrast colors
- Clear text labels
- Simplified interface (no clutter)


