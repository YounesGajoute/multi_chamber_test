# Sequential Scan Option - User Guide

**For:** Lear Team – Grommet EB & Body Lines  
**Version:** 1.0  
**Date:** October 31, 2025

---

## 📖 TABLE OF CONTENTS

1. [Introduction](#introduction)
2. [User Roles](#user-roles)
3. [Operating Modes](#operating-modes)
4. [Operator Workflow](#operator-workflow)
5. [Quality Override Workflow](#quality-override-workflow)
6. [Admin Functions](#admin-functions)
7. [Troubleshooting](#troubleshooting)

---

## INTRODUCTION

The Sequential Scan Option adds barcode tracking and validation to the Chamber Test System. Every part gets a unique 9-digit barcode that must be scanned in sequence.

### **What's New:**
- ✅ Barcode format: **XXXX-YYYYY** (e.g., EB34-00147)
- ✅ Sequential counter validation (must scan in order)
- ✅ Duplicate detection (same barcode can't be tested twice)
- ✅ Quality override system (for rework scenarios)
- ✅ Complete traceability

---

## USER ROLES

### **1. OPERATOR** 👷
**What you can do:**
- Scan barcodes and run tests
- View test results
- Request quality override (cannot approve yourself)

**What you CANNOT do:**
- Override counter errors
- Reset counter
- Change system settings

### **2. MAINTENANCE** 🔧
**What you can do:**
- Everything OPERATOR can do
- Calibrate chambers
- View settings

**What you CANNOT do:**
- Override counter errors
- Reset counter

### **3. QUALITY** ✅ **(NEW ROLE)**
**What you can do:**
- Everything OPERATOR can do
- **Override counter validation errors**
- Authorize rework items
- View scan history and override logs

**Key Responsibility:**
- Authorize overrides when production issues occur
- Verify rework parts can be retested

### **4. ADMIN** 👨‍💼
**What you can do:**
- Everything (full system access)
- Reset counter manually
- Configure scan mode
- Manage users

---

## OPERATING MODES

### **Counter Mode** (Default - New System)

All validation enabled:
- ✅ Barcode must be in correct format
- ✅ Counter must follow +1 sequence
- ✅ Duplicates blocked
- ✅ Complete audit trail

**Use when:** Normal production operation

### **Simple Mode** (Legacy - Backward Compatible)

Validation disabled:
- ❌ No counter validation
- ❌ No duplicate checking
- ✅ Old workflow works unchanged

**Use when:** Emergency situations only (admin can enable)

---

## OPERATOR WORKFLOW

### **Step-by-Step: Normal Test**

#### **Step 1: Login**
1. Scan your badge OR type username/password
2. Click "Login"

#### **Step 2: Scan Part Barcode**
1. Scan the part barcode (e.g., **EB34-00147**)
2. System validates:
   - ✅ Format correct? (XXXX-YYYYY)
   - ✅ Next in sequence? (+1 from last)
   - ✅ Not duplicate? (never scanned before)

**If validation successful:**
- ✅ Green checkmark appears
- ✅ Reference loaded automatically
- ✅ "Start Test" button enabled

**If validation fails:**
- ❌ Red X appears with error message
- ❌ "Start Test" button disabled
- ❌ See troubleshooting below

#### **Step 3: Start Test**
1. Click "Start Test" button
2. Test runs normally
3. Result saved with barcode

#### **Step 4: Print Label**
1. Test result label prints with **exact barcode** scanned
2. Attach label to part

---

## QUALITY OVERRIDE WORKFLOW

### **When Override Is Needed**

**Scenario:** Operator scans barcode but system shows error

**Example:**
```
Operator scans: EB34-00150
System expects: EB34-00148
Error: "Counter Sequence Error - Expected 00148, scanned 00150"
```

### **Step-by-Step: Override Process**

#### **Step 1: Operator Requests Override**
1. Operator sees error message
2. Calls quality personnel to station
3. Explains situation

#### **Step 2: Quality Personnel Response**

**If Part Should NOT Be Tested:**
- Quality reviews error
- Instructs operator to find correct part (00148)
- No override needed

**If Override Is Justified (Rework/Special Case):**
- Quality reviews error
- Decides override is appropriate
- Proceeds to authentication

#### **Step 3: Override Authentication**

Quality override dialog appears:

```
⚠ Quality Override Required
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Error Information:
  Barcode:    EB34-00150
  Error:      Sequence Error
  Details:    Expected 00148, scanned 00150

Quality Personnel Authentication:
  Username: [_____________]
  Password: [_____________] (type or scan badge)

Override Reason:
  [Rework - Part returned for retest     ▼]

Comment (optional):
  [________________________________]

        [Cancel]    [Authorize Override]
```

1. Quality enters **their** username/password
   - Can type OR scan badge
2. Selects override reason from dropdown:
   - Rework - Part returned for retest
   - Production Issue - Out of sequence manufacturing
   - System Error - Counter system malfunction
   - Special Approval - Management authorized
   - Other - See comments
3. Adds comment if needed (required for some reasons)
4. Clicks "Authorize Override"

#### **Step 4: Override Accepted**
- ✅ System accepts barcode with override flag
- ✅ Reference loads
- ✅ Test can proceed
- ✅ Override recorded in audit log
- ⚠ Label will show override was used

### **Important Notes for Quality Personnel:**

**✅ You CAN override:**
- Sequence errors (out of order scanning)

**❌ You CANNOT override:**
- Format errors (invalid barcode)
- Duplicate errors (already tested - use rework process instead)

**⚠️ Override Limits:**
- Max 5 overrides per hour
- Max 20 overrides per day
- System alerts admin if limits approached

---

## ADMIN FUNCTIONS

### **1. Manual Counter Reset**

**When to use:** Counter becomes corrupted or needs reset

**How to do it:**
1. Login as Admin
2. Go to Settings → Scan Mode
3. Click "Reset Counter"
4. Enter reason for reset
5. Confirm

**Warning:** This creates gap in traceability - use only when necessary

### **2. Switch Scan Mode**

**Counter Mode → Simple Mode:**
1. Login as Admin
2. Go to Settings → Scan Mode
3. Select "Simple Mode"
4. Confirm

**Use Case:** Emergency situation where counter system causes production stoppage

**Simple Mode → Counter Mode:**
1. Login as Admin
2. Go to Settings → Scan Mode
3. Select "Counter Mode"
4. System resumes validation

### **3. View Scan History**

1. Login as Admin or Quality
2. Go to Settings → Scan Mode → History
3. Filter by:
   - Date range
   - Reference ID
   - User
   - Override only
4. Export to CSV if needed

### **4. View Override Log**

1. Login as Admin
2. Go to Settings → Users → Override Activity
3. See all overrides with:
   - Date/time
   - User who authorized
   - Barcode affected
   - Reason
   - Test result

### **5. Create Quality Users**

1. Login as Admin
2. Go to Settings → Users
3. Click "Add User"
4. Fill details:
   - Username
   - Password
   - Role: **QUALITY** ← Important!
   - ID Number
5. Save

---

## TROUBLESHOOTING

### **Problem 1: "Counter Sequence Error"**

**Error Message:**
```
Counter Sequence Error
Expected: 00148
Scanned: 00150

Please scan barcode ending with 00148
Or contact your supervisor for assistance
```

**Cause:** Barcode scanned out of sequence

**Solutions:**

**Option A: Find Correct Part (Preferred)**
1. Operator finds physical part with correct barcode (00148)
2. Scans correct barcode
3. Test proceeds normally

**Option B: Quality Override (If Justified)**
1. Call quality personnel
2. Quality reviews situation
3. If appropriate, quality authorizes override
4. Test proceeds with override flag

**Prevention:** Scan parts in printed order

---

### **Problem 2: "Duplicate Barcode Detected"**

**Error Message:**
```
Duplicate Barcode Detected
Barcode: EB34-00147
Previously scanned: 2025-10-14 10:23
By operator: Hamid
Test result: FAIL

This barcode has already been tested.
Contact your supervisor if this is a rework item.
```

**Cause:** Part already tested with this barcode

**Solutions:**

**If Part is NEW:**
- Error! Barcode labels may be duplicate
- Contact supervisor immediately
- Do NOT test this part

**If Part is REWORK:**
- This is expected - part failed and returned
- **Cannot use same barcode twice**
- Part must be re-labeled with new barcode
- Then scan new barcode

**Prevention:** Rework parts must get new barcodes

---

### **Problem 3: "Invalid Barcode Format"**

**Error Message:**
```
Invalid barcode format. Expected: XXXX-YYYYY
(e.g., EB34-00147)
Received: EB3400147
```

**Cause:** Barcode missing dash or wrong format

**Solutions:**
1. Verify barcode on part label
2. If label damaged, request new label
3. If scanner error, try scanning again
4. Check barcode format: Must be **XXXX-YYYYY**

**Prevention:** Ensure labels printed correctly

---

### **Problem 4: Scanner Not Working**

**Symptoms:** Barcode doesn't scan, nothing happens

**Solutions:**
1. Check scanner connection (USB)
2. Test scanner (scan barcode on manual)
3. Restart scanner (unplug, replug)
4. If still not working, contact maintenance
5. **Temporary:** Type barcode manually

---

### **Problem 5: "Counter System Not Available"**

**Error Message:**
```
Counter system not available
Please contact system administrator
```

**Cause:** Counter database issue or system error

**Solutions:**
1. Contact admin immediately
2. Admin checks:
   - Database file exists (data/counter.db)
   - No disk space issues
   - No file permission issues
3. If critical, admin can enable Simple Mode temporarily
4. After fix, switch back to Counter Mode

---

## 💡 BEST PRACTICES

### **For Operators:**
1. ✅ Scan parts in sequence order
2. ✅ Double-check barcode before scanning
3. ✅ Report scanning issues immediately
4. ✅ Don't force-test with errors - call quality

### **For Quality Personnel:**
1. ✅ Only override when truly justified
2. ✅ Always add detailed comments
3. ✅ Verify reason before authorizing
4. ✅ Monitor your override count (stay under limits)
5. ✅ Never share your password

### **For Admins:**
1. ✅ Monitor override frequency daily
2. ✅ Investigate high override users
3. ✅ Regular counter database backups
4. ✅ Keep Simple Mode for emergencies only
5. ✅ Train all users properly

---

## 📊 COUNTER DISPLAY

On main screen, you'll see counter status:

```
Status: Ready | Counter: 00147 | Reference: EB34 | Scans: 523
```

**Meanings:**
- **Counter:** Next expected counter value
- **Reference:** Last scanned reference
- **Scans:** Total scans today

**Visual Indicators:**
- ✅ **Green checkmark:** Scan accepted
- ⚠ **Yellow warning:** Override applied
- ❌ **Red X:** Validation failed

---

## 🆘 EMERGENCY PROCEDURES

### **Production Stoppage Due to Counter System:**

**If counter system blocks ALL production:**

1. Contact admin immediately
2. Admin assesses situation
3. Admin can enable "Emergency Bypass":
   ```
   Settings → Scan Mode → Emergency Bypass
   ```
4. All validation temporarily disabled
5. Production can continue
6. **Fix underlying issue ASAP**
7. Disable emergency bypass when fixed

**Warning:** Emergency bypass disables ALL traceability!

---

## 📞 SUPPORT

**For Questions:**
- Operators → Call Quality or Maintenance
- Quality → Call Admin
- Admin → Contact Younes Gajoute (younes.gajoute@techma.ma)

**For Errors:**
1. Note exact error message
2. Note barcode that caused error
3. Note time of error
4. Contact appropriate personnel above

---

## ✅ QUICK REFERENCE

### **Barcode Format:**
- Format: **XXXX-YYYYY**
- Example: **EB34-00147**
- Must have dash!

### **Counter Rules:**
- ✅ Must scan in sequence (+1 each time)
- ✅ Duplicates blocked
- ✅ Auto-reset at 99999 → 00001

### **Override Rules:**
- ⚠️ Quality or Admin only
- ⚠️ Password required every time
- ⚠️ Only sequence errors
- ⚠️ Cannot override duplicates or format errors
- ⚠️ Limits: 5/hour, 20/day

### **Emergency:**
- 🚨 Simple Mode = No validation
- 🚨 Emergency Bypass = Disable everything
- 🚨 Use only when critical!

---

**End of User Guide**  
**Version 1.0 - October 2025**

