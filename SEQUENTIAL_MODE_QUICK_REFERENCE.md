# Sequential Mode - Quick Reference Guide

**For Operators and Quality Personnel**

---

## 🎯 THREE TEST MODES

### 1️⃣ MANUAL MODE
**Use for:** Testing, calibration, troubleshooting

```
┌────────────────────────────────────┐
│ ⚙️  Test Configuration            │
│ Using chamber parameters from      │
│ settings.                          │
└────────────────────────────────────┘
```

- ❌ No barcode required
- ⚙️ Parameters from settings
- 🔧 Best for: Development, calibration

**How to start test:**
1. Click [Start Test]
2. Test begins immediately

---

### 2️⃣ REFERENCE MODE (Legacy)
**Use for:** Backward compatibility, transition period

```
┌────────────────────────────────────┐
│ 📋 Test Reference                 │
│ Scan a barcode to load test       │
│ parameters (legacy mode, no        │
│ counter validation).               │
│                                    │
│ Scan Barcode: [________]          │
│ Current Reference: EB34            │
└────────────────────────────────────┘
```

- ✅ Barcode required
- 📋 Loads parameters from database
- ❌ No counter validation
- 📝 Best for: Migration period

**How to start test:**
1. Scan barcode (any format)
2. Reference loads automatically
3. Click [Start Test]

---

### 3️⃣ SEQUENTIAL MODE (Production) ⭐
**Use for:** Normal production, ISO compliance

```
┌────────────────────────────────────┐
│ 🔢 Sequential Scan Test           │
│ Scan barcode (9 chars: EB3400150) │
│ - Counter validation enabled.      │
│                                    │
│ Scan Barcode: [________]          │
│ Current Reference: EB34            │
├────────────────────────────────────┤
│ Counter: 00150 | Reference: EB34 | Scans: 47│
└────────────────────────────────────┘
```

- ✅ Barcode required (9 chars, NO DASH)
- 📋 Loads parameters from database
- ✅ Counter validation (+1 sequence)
- 🔒 Duplicate detection
- 🛡️ Quality override system
- 📊 Complete audit trail
- 🎯 Best for: Production, ISO 9001 compliance

**How to start test:**
1. Scan barcode (e.g., `EB3400150`)
2. System validates counter
3. If valid: Reference loads
4. If error: Override dialog (Quality only)
5. Click [Start Test]

---

## 📝 BARCODE FORMAT (Sequential Mode)

### Physical Barcode
```
EB3400150
```

### Structure
```
E  B  3  4  0  0  1  5  0
└────┬────┘ └──────┬─────┘
 Reference   Counter
  (4 chars)  (5 digits)
   "EB34"     150
```

### Rules
- **Total:** 9 characters
- **NO DASH** between reference and counter
- **Reference:** First 4 characters (alphanumeric)
- **Counter:** Last 5 digits (00000 to 99999)

### Examples
| Barcode | Reference | Counter | Valid? |
|---------|-----------|---------|--------|
| `EB3400150` | EB34 | 150 | ✅ YES |
| `GB1200025` | GB12 | 25 | ✅ YES |
| `TC5099999` | TC50 | 99999 | ✅ YES |
| `EB34-00150` | - | - | ❌ NO (has dash) |
| `EB3400` | - | - | ❌ NO (too short) |
| `EB34ABC50` | - | - | ❌ NO (letters in counter) |

---

## ⚠️ SEQUENTIAL MODE ERRORS

### 1. Sequence Error
**Example:** Expected 00151, but scanned 00153

```
┌─────────────────────────────────────┐
│ ❌ Counter Sequence Error           │
│                                     │
│ Expected counter: 00151             │
│ Scanned counter:  00153             │
│                                     │
│ The counter jumped by 2 steps.     │
│ Missing barcodes: 00151, 00152     │
└─────────────────────────────────────┘
```

**What to do:**
- **Operator:** Contact Quality personnel
- **Quality:** Use override if justified (see below)

---

### 2. Duplicate Error
**Example:** Barcode EB3400150 already scanned

```
┌─────────────────────────────────────┐
│ ❌ Duplicate Barcode                │
│                                     │
│ Barcode: EB3400150                  │
│ Already scanned at: 14:32:15       │
│                                     │
│ This barcode cannot be used again. │
└─────────────────────────────────────┘
```

**What to do:**
- **Cannot override** - This is a hard block
- Use the next barcode in sequence

---

### 3. Format Error
**Example:** Invalid barcode format

```
┌─────────────────────────────────────┐
│ ❌ Invalid Barcode Format           │
│                                     │
│ Expected: RRRRCCCC                  │
│ Example:  EB3400150                 │
│ Received: EB34-00150                │
│                                     │
│ Remove dash and scan again.        │
└─────────────────────────────────────┘
```

**What to do:**
- Check barcode label
- Ensure scanner outputs 9 characters (NO DASH)
- Contact IT if scanner misconfigured

---

## 🛡️ QUALITY OVERRIDE (Sequential Mode Only)

### When Can You Override?
✅ **YES - Can Override:**
- Counter sequence errors (jumped counter)
- Out-of-order scanning (valid reason)

❌ **NO - Cannot Override:**
- Duplicate barcodes (hard block)
- Invalid format errors

---

### Override Process

#### Step 1: Error Detected
```
┌─────────────────────────────────────┐
│ ❌ Counter Sequence Error           │
│                                     │
│ Expected: 00151                     │
│ Scanned:  00153                     │
│                                     │
│ [Contact Quality] [Cancel]         │
└─────────────────────────────────────┘
```

#### Step 2: Quality Re-Authentication
```
┌─────────────────────────────────────┐
│ 🛡️ Quality Override Required        │
│                                     │
│ Username: [__________]              │
│ Password: [__________]              │
│                                     │
│ [Authenticate] [Cancel]            │
└─────────────────────────────────────┘
```

Only users with **QUALITY** role can authenticate

#### Step 3: Provide Reason
```
┌─────────────────────────────────────┐
│ 📝 Override Reason                  │
│                                     │
│ Category:                           │
│ ○ Production Error                  │
│ ○ Rework/Repair                     │
│ ● Engineering Change                │
│ ○ Customer Return                   │
│                                     │
│ Comments: [___________________]    │
│                                     │
│ [Apply Override] [Cancel]          │
└─────────────────────────────────────┘
```

#### Step 4: Override Applied
```
┌─────────────────────────────────────┐
│ ✅ Override Applied                 │
│                                     │
│ Barcode: EB3400153                  │
│ Authorized by: J.Smith              │
│ Reason: Engineering Change          │
│                                     │
│ Test can now proceed.              │
└─────────────────────────────────────┘
```

**Important:**
- Override is logged in audit trail
- Cannot be undone
- ISO traceability maintained

---

## 📊 COUNTER STATUS DISPLAY

### Location
Below the main status message at the top of the screen

### Format
```
Counter: 00150 | Reference: EB34 | Scans Today: 47
```

### Fields
- **Counter:** Current counter value (5 digits, zero-padded)
- **Reference:** Current reference ID (4 characters)
- **Scans Today:** Total scans since midnight

### When Visible?
- Always visible in Sequential mode
- Updates after each successful scan
- Shows "-" when no barcode scanned yet

---

## 🔄 MODE SWITCHING

### How to Switch Modes

1. Go to **Settings** tab
2. Find **Test Mode** dropdown
3. Select desired mode:
   - Manual
   - Reference (Legacy)
   - Sequential (Production) ⭐

4. Click **Apply**

### What Happens?
- Main Tab UI updates immediately
- Any loaded reference is cleared
- Counter display shows/hides based on mode
- Barcode entry shown/hidden based on mode

---

## 🎯 RECOMMENDED WORKFLOW

### Production (Normal Operation)
```
1. Set mode to: Sequential
2. Scan barcode: EB3400150
3. Verify reference loaded
4. Check counter display
5. Start test
6. Test completes
7. Scan next barcode: EB3400151
8. Repeat
```

### Testing/Calibration
```
1. Set mode to: Manual
2. Start test immediately
3. No barcode required
```

### Legacy Support
```
1. Set mode to: Reference
2. Scan any barcode format
3. Reference loads (no counter check)
4. Start test
```

---

## 🔍 TROUBLESHOOTING

### Problem: "Please scan a barcode before starting the test"
**Solution:** Scan a valid barcode first, then click Start Test

### Problem: "Counter sequence error"
**Solution:** 
- Check if barcode is correct
- Contact Quality for override if needed
- Never skip barcodes without authorization

### Problem: "Duplicate barcode"
**Solution:** 
- This barcode was already used
- Use the next barcode in sequence
- Cannot be overridden

### Problem: "Invalid barcode format"
**Solution:**
- Ensure barcode is 9 characters
- No dash between reference and counter
- Example: `EB3400150` (not `EB34-00150`)

### Problem: Counter display shows "-----"
**Solution:** 
- No barcode scanned yet
- Scan a barcode to initialize counter

### Problem: Cannot switch to Sequential mode
**Solution:**
- Check if mode switching is allowed
- May require admin permission
- Contact IT/Admin

---

## 📞 SUPPORT

### For Operators
- **Barcode scanning issues:** Contact Quality
- **Test failures:** Follow standard procedure
- **Counter errors:** Contact Quality for override

### For Quality Personnel
- **Override requests:** Authenticate and provide reason
- **Audit trail queries:** Check scan_history database
- **Counter reset:** Contact Admin (requires authorization)

### For Administrators
- **Mode configuration:** Edit test_mode.json
- **Counter database:** Check counter.db
- **System issues:** Check logs in /var/log/

---

## 📚 RELATED DOCUMENTS

- `TAB_MAIN_SEQUENTIAL_UPDATE.md` - Technical update details
- `SEQUENTIAL_SCAN_USER_GUIDE.md` - Complete user guide
- `DATABASE_SCHEMA_UPGRADE_ANALYSIS.md` - Database structure
- `BARCODE_FORMAT_UPDATE.md` - Barcode format specification

---

## ✅ CHECKLIST

### Before Production Use
- [ ] Test mode set to "Sequential"
- [ ] Barcode scanner configured (9 chars, NO DASH)
- [ ] Quality personnel trained on override process
- [ ] Operators trained on barcode scanning
- [ ] Database backup completed
- [ ] Counter initialized correctly

### Daily Startup
- [ ] Verify mode is "Sequential"
- [ ] Check counter display visible
- [ ] Scan test barcode to verify system
- [ ] Check scan statistics (should reset daily)

---

**Quick Tips:**
- ⚡ Sequential mode = Production mode (use this normally)
- 🔢 Barcode format: 9 characters, NO DASH
- 🛡️ Only Quality can override sequence errors
- 📊 Counter display shows current status
- ⚙️ Manual mode for testing/calibration only

---

**Print this page and post near the testing station!**

**Version:** 1.0  
**Date:** October 31, 2025  
**Status:** ✅ READY FOR PRODUCTION

