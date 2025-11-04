# 🎯 BARCODE FORMAT - QUICK REFERENCE

**Date:** October 31, 2025  
**Format:** 9 characters, NO DASH

---

## ✅ CORRECT FORMAT

```
Physical Label:  EB3400150
                 │││││││││
                 └┬┘└──┬─┘
              Reference Counter
              (4 chars)(5 digits)
```

---

## 📊 EXAMPLES

### ✅ Valid Barcodes

```
EB3400001  →  Reference: EB34,  Counter: 1
EB3400150  →  Reference: EB34,  Counter: 150
EB3499999  →  Reference: EB34,  Counter: 99999
GB1200025  →  Reference: GB12,  Counter: 25
TC5012345  →  Reference: TC50,  Counter: 12345
```

### ❌ Invalid Barcodes

```
EB34-00150  ❌  Has dash (reject)
EB3400      ❌  Too short (reject)
EB34001500  ❌  Too long (reject)
EB34ABC50   ❌  Letters in counter (reject)
```

---

## 🔍 PARSING

### Python Code

```python
barcode = "EB3400150"  # Scanned value

# Extract components
reference_id = barcode[0:4]     # "EB34"
counter_str = barcode[4:9]      # "00150"
counter_value = int(counter_str) # 150
```

### Validation Rules

```python
# Rule 1: Length must be exactly 9
len(barcode) == 9

# Rule 2: First 4 chars = alphanumeric (reference)
barcode[0:4].isalnum()

# Rule 3: Last 5 chars = numeric (counter)
barcode[4:9].isdigit()

# Rule 4: Counter 0-99999
0 <= int(barcode[4:9]) <= 99999
```

---

## 🔄 WORKFLOW

### Scanner → System

```
1. Scanner reads label:        EB3400150
2. System receives:            "EB3400150"
3. Parse reference:            barcode[0:4] = "EB34"
4. Parse counter:              barcode[4:9] = "00150" → 150
5. Lookup reference:           SELECT ... WHERE barcode='EB34'
6. Validate counter:           Check sequence, duplicates
7. Store in database:          barcode = "EB3400150"
```

---

## 💾 DATABASE

### Counter Database (counter.db)

```sql
INSERT INTO scan_history (
    barcode,        -- "EB3400150" (NO dash)
    reference_id,   -- "EB34"
    counter_value   -- 150
) VALUES ('EB3400150', 'EB34', 150);
```

### Main Database (techmac_unified.db)

```sql
-- test_references: Only 4-char reference ID
SELECT * FROM test_references WHERE barcode = 'EB34';

-- test_runs: Full 9-char barcode
INSERT INTO test_runs (scanned_barcode, counter_value)
VALUES ('EB3400150', 150);
```

---

## 🎨 UI DISPLAY

### Storage vs Display

```python
# ✅ STORAGE (in database)
barcode = "EB3400150"  # NO dash

# ⚠️ DISPLAY (optional, for humans)
display = "EB34-00150"  # WITH dash (readable)

# Rule: Always store WITHOUT dash, 
#       optionally display WITH dash
```

---

## ❌ ERROR MESSAGES

### Length Error

```
Invalid barcode length: 10 characters (expected 9)
Format: RRRRCCCC (4 chars + 5 digits)
Example: EB3400150
```

### Pattern Error

```
Invalid barcode format
Expected: RRRRCCCC (4 alphanumeric + 5 numeric)
Example: EB3400150 (EB34 = reference, 00150 = counter)
```

---

## 🔧 UPDATED MODULES

```
✅ core/global_counter_manager.py
   • Regex: ^([A-Z0-9]{4})(\d{5})$
   • Parse: [0:4] + [4:9]

✅ core/test_manager.py
   • Reference mode: 9-char parsing
   • Sequential mode: full validation
```

---

## 📋 CHEAT SHEET

| Item | Value |
|------|-------|
| **Total Length** | 9 characters |
| **Dash** | ❌ NO (never) |
| **Reference** | Position [0:4] (4 chars) |
| **Counter** | Position [4:9] (5 digits) |
| **Example** | EB3400150 |
| **Regex** | `^([A-Z0-9]{4})(\d{5})$` |

---

## 🚀 QUICK TEST

```python
# Test in Python
barcode = "EB3400150"
assert len(barcode) == 9, "Must be 9 chars"
assert barcode[4:].isdigit(), "Last 5 must be digits"
print(f"Valid! Ref: {barcode[0:4]}, Counter: {int(barcode[4:9])}")
```

---

## 💡 REMEMBER

✅ **Scanned:** `EB3400150` (NO dash)  
✅ **Stored:** `EB3400150` (NO dash)  
⚠️ **Displayed:** `EB34-00150` (optional dash for readability)

**The dash is ONLY for display, NEVER in the actual data!**

---

**Quick Reference Card**  
**Print this page and keep it handy!** 📄


