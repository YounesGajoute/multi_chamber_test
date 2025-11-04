# Sequential Mode Deployment Checklist

**Date:** October 31, 2025  
**Status:** Ready for Production Deployment  
**File:** `ui/tab_main.py` (Updated)

---

## ✅ PRE-DEPLOYMENT CHECKLIST

### Code Quality
- [x] ✅ Code updated in `ui/tab_main.py`
- [x] ✅ No linting errors
- [x] ✅ No syntax errors
- [x] ✅ All imports resolved
- [x] ✅ Backward compatible
- [x] ✅ Integration modules verified:
  - [x] `ui/main_tab_counter_integration.py`
  - [x] `core/global_counter_manager.py`
  - [x] `core/test_manager.py`
  - [x] `ui/quality_override_dialog.py`
  - [x] `database/counter_db.py`

### Documentation
- [x] ✅ Technical guide: `TAB_MAIN_SEQUENTIAL_UPDATE.md`
- [x] ✅ Quick reference: `SEQUENTIAL_MODE_QUICK_REFERENCE.md`
- [x] ✅ Deployment checklist: `SEQUENTIAL_MODE_DEPLOYMENT_CHECKLIST.md`
- [x] ✅ User guide: `SEQUENTIAL_SCAN_USER_GUIDE.md`
- [x] ✅ Barcode format: `BARCODE_FORMAT_UPDATE.md`

### Database
- [ ] ⏳ Database backup completed
- [ ] ⏳ Counter database (`counter.db`) initialized
- [ ] ⏳ Main database (`techmac_unified.db`) accessible
- [ ] ⏳ Reference data loaded

---

## 🔧 DEPLOYMENT STEPS

### 1. Backup (CRITICAL)
```bash
# Backup current system
cd /home/bot/multi_chamber_test
cp -r . ../multi_chamber_test_backup_$(date +%Y%m%d_%H%M%S)

# Backup databases
cp ~/Desktop/techmac_unified.db ~/Desktop/techmac_unified.db.backup
cp ~/Desktop/counter.db ~/Desktop/counter.db.backup 2>/dev/null || true
```
- [ ] ⏳ Backup completed
- [ ] ⏳ Backup verified

---

### 2. Stop Application
```bash
# Stop the application if running
pkill -f "python.*main_window.py" || true
```
- [ ] ⏳ Application stopped

---

### 3. Deploy Updated File
```bash
# Copy updated tab_main.py to production
cp ui/tab_main.py /path/to/production/ui/tab_main.py
```
- [ ] ⏳ File deployed
- [ ] ⏳ File permissions set (chmod 644)

---

### 4. Verify Integration Files
```bash
# Check all integration files exist
ls -la ui/main_tab_counter_integration.py
ls -la core/global_counter_manager.py
ls -la core/test_manager.py
ls -la ui/quality_override_dialog.py
ls -la database/counter_db.py
```
- [ ] ⏳ All files present

---

### 5. Initialize Counter Database
```bash
# Initialize counter database if not exists
python -c "
from database.counter_db import CounterDatabase
counter_db = CounterDatabase()
print('Counter database initialized')
"
```
- [ ] ⏳ Counter database initialized
- [ ] ⏳ Tables created (counter_state, scan_history, counter_overrides)

---

### 6. Start Application
```bash
# Start application
cd /home/bot/multi_chamber_test
python ui/main_window.py &
```
- [ ] ⏳ Application started
- [ ] ⏳ No startup errors

---

## 🧪 POST-DEPLOYMENT TESTING

### Basic Functionality
- [ ] ⏳ Application launches successfully
- [ ] ⏳ Main Tab loads without errors
- [ ] ⏳ Status display visible
- [ ] ⏳ Counter status display visible

---

### Manual Mode Testing
1. [ ] ⏳ Switch to Manual mode
2. [ ] ⏳ Verify no barcode entry shown
3. [ ] ⏳ Verify description: "Using chamber parameters from settings"
4. [ ] ⏳ Start test without barcode
5. [ ] ⏳ Test runs successfully

---

### Reference Mode Testing (Legacy)
1. [ ] ⏳ Switch to Reference mode
2. [ ] ⏳ Verify barcode entry shown
3. [ ] ⏳ Verify description: "legacy mode, no counter validation"
4. [ ] ⏳ Scan test barcode
5. [ ] ⏳ Reference loads successfully
6. [ ] ⏳ No counter validation occurs
7. [ ] ⏳ Start test
8. [ ] ⏳ Test runs successfully

---

### Sequential Mode Testing (Critical)
1. [ ] ⏳ Switch to Sequential mode
2. [ ] ⏳ Verify title: "Sequential Scan Test"
3. [ ] ⏳ Verify description: "Scan barcode (9 chars: EB3400150)"
4. [ ] ⏳ Verify counter status display visible
5. [ ] ⏳ Counter display shows: "Counter: ----- | Reference: ---- | Scans Today: 0"

#### Test Case 1: Valid First Scan
1. [ ] ⏳ Scan barcode: `EB3400001`
2. [ ] ⏳ Barcode format validated (9 chars)
3. [ ] ⏳ Reference extracted: `EB34`
4. [ ] ⏳ Counter extracted: `1`
5. [ ] ⏳ Reference loaded from database
6. [ ] ⏳ Counter display updated: "Counter: 00001 | Reference: EB34 | Scans: 1"
7. [ ] ⏳ Success message: "✓ Barcode EB3400001 validated"
8. [ ] ⏳ Current Reference shows: "Current: EB34"
9. [ ] ⏳ Start Test enabled

#### Test Case 2: Valid Sequential Scan
1. [ ] ⏳ Scan barcode: `EB3400002`
2. [ ] ⏳ Sequence validated (expected 2, scanned 2)
3. [ ] ⏳ Counter display: "Counter: 00002 | Reference: EB34 | Scans: 2"
4. [ ] ⏳ Success message shown
5. [ ] ⏳ Start Test enabled

#### Test Case 3: Duplicate Detection
1. [ ] ⏳ Scan same barcode again: `EB3400002`
2. [ ] ⏳ Error: "Duplicate Barcode"
3. [ ] ⏳ Error details shown (previously scanned at...)
4. [ ] ⏳ Barcode field cleared
5. [ ] ⏳ Start Test disabled

#### Test Case 4: Sequence Error (No Override)
1. [ ] ⏳ Scan barcode: `EB3400005` (skipped 3 and 4)
2. [ ] ⏳ Error: "Counter Sequence Error"
3. [ ] ⏳ Expected counter shown: `00003`
4. [ ] ⏳ Scanned counter shown: `00005`
5. [ ] ⏳ Error message: "Counter jumped by 2"
6. [ ] ⏳ If user is Operator: Error dialog only
7. [ ] ⏳ Barcode field cleared
8. [ ] ⏳ Start Test disabled

#### Test Case 5: Sequence Error (With Quality Override)
1. [ ] ⏳ Login as Quality user
2. [ ] ⏳ Scan barcode: `EB3400006` (skipped counter)
3. [ ] ⏳ Error: "Counter Sequence Error"
4. [ ] ⏳ Override dialog appears
5. [ ] ⏳ Re-authentication required
6. [ ] ⏳ Enter Quality username/password
7. [ ] ⏳ Authentication succeeds
8. [ ] ⏳ Override reason dialog appears
9. [ ] ⏳ Select reason category
10. [ ] ⏳ Enter comment
11. [ ] ⏳ Click "Apply Override"
12. [ ] ⏳ Override applied successfully
13. [ ] ⏳ Success message: "✓ Barcode EB3400006 validated [OVERRIDE]"
14. [ ] ⏳ Counter display updated
15. [ ] ⏳ Start Test enabled
16. [ ] ⏳ Override logged in `counter_overrides` table

#### Test Case 6: Invalid Format
1. [ ] ⏳ Scan barcode: `EB34-00007` (has dash)
2. [ ] ⏳ Error: "Invalid Barcode Format"
3. [ ] ⏳ Error message shows expected format
4. [ ] ⏳ Barcode field cleared

#### Test Case 7: Short Barcode
1. [ ] ⏳ Scan barcode: `EB3400` (too short)
2. [ ] ⏳ Error: "Invalid barcode length: 6 characters (expected 9)"
3. [ ] ⏳ Barcode field cleared

#### Test Case 8: Test Execution
1. [ ] ⏳ Scan valid sequential barcode
2. [ ] ⏳ Click "Start Test"
3. [ ] ⏳ Test starts successfully
4. [ ] ⏳ Test completes
5. [ ] ⏳ Result saved to database
6. [ ] ⏳ Counter not incremented (counter only increments on scan, not test)
7. [ ] ⏳ Ready for next barcode scan

---

### Barcode Scanner Testing
- [ ] ⏳ Physical barcode scanner connected
- [ ] ⏳ Scanner outputs 9 characters
- [ ] ⏳ Scanner does NOT output dash
- [ ] ⏳ Scanner auto-submits (simulates Enter key)
- [ ] ⏳ Barcode entry auto-focuses after scan
- [ ] ⏳ Multiple rapid scans handled correctly

---

### Database Verification
```sql
-- Check scan_history table
SELECT * FROM scan_history ORDER BY scanned_at DESC LIMIT 10;

-- Check counter_state table
SELECT * FROM counter_state;

-- Check counter_overrides table (if any overrides were applied)
SELECT * FROM counter_overrides ORDER BY override_timestamp DESC;
```
- [ ] ⏳ Scan history records created
- [ ] ⏳ Counter state updated correctly
- [ ] ⏳ Override records created (if tested)
- [ ] ⏳ All foreign keys valid

---

### UI/UX Testing
- [ ] ⏳ Mode switching smooth (no errors)
- [ ] ⏳ Barcode entry visible/hidden correctly per mode
- [ ] ⏳ Counter status display visible/hidden correctly
- [ ] ⏳ Status messages clear and accurate
- [ ] ⏳ Error messages helpful
- [ ] ⏳ Override dialog UI functional
- [ ] ⏳ No UI freezing or lag
- [ ] ⏳ Tab switching works correctly

---

## 👥 USER TRAINING

### Operators
- [ ] ⏳ Trained on Sequential mode
- [ ] ⏳ Understand barcode format (9 chars, NO DASH)
- [ ] ⏳ Know how to scan barcodes
- [ ] ⏳ Understand counter display
- [ ] ⏳ Know when to contact Quality
- [ ] ⏳ Have quick reference guide

### Quality Personnel
- [ ] ⏳ Trained on override process
- [ ] ⏳ Understand re-authentication requirement
- [ ] ⏳ Know override reason categories
- [ ] ⏳ Understand audit trail implications
- [ ] ⏳ Know when overrides are justified
- [ ] ⏳ Have quick reference guide

### Administrators
- [ ] ⏳ Know how to switch modes
- [ ] ⏳ Understand database structure
- [ ] ⏳ Can access counter statistics
- [ ] ⏳ Know how to reset counter (if needed)
- [ ] ⏳ Have technical documentation

---

## 📊 MONITORING

### First Week After Deployment
- [ ] Monitor for errors daily
- [ ] Check counter sequence for gaps
- [ ] Review override logs
- [ ] Gather user feedback
- [ ] Check database performance

### Metrics to Track
- [ ] Total scans per day
- [ ] Number of sequence errors
- [ ] Number of overrides
- [ ] Number of duplicates blocked
- [ ] Test completion rate
- [ ] System uptime

---

## 🚨 ROLLBACK PLAN

### If Issues Occur
```bash
# Stop application
pkill -f "python.*main_window.py"

# Restore backup
cd /home/bot
rm -rf multi_chamber_test
mv multi_chamber_test_backup_YYYYMMDD_HHMMSS multi_chamber_test

# Restore databases
cp ~/Desktop/techmac_unified.db.backup ~/Desktop/techmac_unified.db
cp ~/Desktop/counter.db.backup ~/Desktop/counter.db

# Restart application
cd multi_chamber_test
python ui/main_window.py &
```

### Rollback Criteria
- Application fails to start
- Critical errors in production
- Data corruption detected
- Performance degradation
- User workflow blocked

---

## 📞 SUPPORT CONTACTS

### Technical Issues
- **Developer:** [Your Name]
- **System Admin:** [Admin Name]
- **Database Admin:** [DBA Name]

### User Issues
- **Quality Lead:** [Quality Name]
- **Production Manager:** [Manager Name]
- **Training Coordinator:** [Trainer Name]

---

## 📝 SIGN-OFF

### Development Team
- [ ] Developer: ________________ Date: ______
- [ ] Code Reviewer: ________________ Date: ______
- [ ] QA Tester: ________________ Date: ______

### Management
- [ ] Quality Manager: ________________ Date: ______
- [ ] Production Manager: ________________ Date: ______
- [ ] IT Manager: ________________ Date: ______

---

## 📚 RELATED DOCUMENTS

1. `TAB_MAIN_SEQUENTIAL_UPDATE.md` - Technical update details
2. `SEQUENTIAL_MODE_QUICK_REFERENCE.md` - Operator quick guide
3. `SEQUENTIAL_SCAN_USER_GUIDE.md` - Complete user manual
4. `BARCODE_FORMAT_UPDATE.md` - Barcode format specification
5. `DATABASE_SCHEMA_UPGRADE_ANALYSIS.md` - Database structure

---

## ✅ FINAL STATUS

- [ ] ⏳ Pre-deployment checklist complete
- [ ] ⏳ Deployment steps complete
- [ ] ⏳ Post-deployment testing complete
- [ ] ⏳ User training complete
- [ ] ⏳ Monitoring plan in place
- [ ] ⏳ Rollback plan ready
- [ ] ⏳ Sign-offs obtained

**DEPLOYMENT STATUS:** ⏳ READY (Pending testing and sign-offs)

---

**Notes:**
- ✅ = Complete
- ⏳ = Pending
- ❌ = Failed/Blocked

**Last Updated:** October 31, 2025  
**Version:** 1.0

