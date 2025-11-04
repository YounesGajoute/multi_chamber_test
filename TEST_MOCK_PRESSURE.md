# 🧪 Mock Pressure Movement Test

**Date:** October 31, 2025  
**Status:** ✅ Implemented - Pressure moves to target

---

## ✅ What Was Fixed

The mock pressure sensor now correctly moves towards the target pressure during tests.

### **Enhanced Features:**

1. **Reads Targets from TestManager** ✅
   - MockTestSimulator now receives TestManager instance
   - Reads `chamber_states[].pressure_target` dynamically
   - Updates targets when reference is loaded

2. **Realistic Pressure Movement** ✅
   - Gradual rise: 15 mbar/sec when inlet valve open
   - Gradual fall: 20 mbar/sec when outlet valve open
   - Holds with noise: ±0.5 mbar when valves closed

3. **Automatic Target Updates** ✅
   - When you load a reference, targets update automatically
   - Example: Load `EBA0` with 150 mbar → mock sensor targets 150 mbar

---

## 🚀 How It Works

### **Step-by-Step Flow:**

```
1. Load Reference (e.g., EBA0)
   └→ TestManager.chamber_states[0].pressure_target = 150 mbar
   
2. MockTestSimulator reads targets every 100ms
   └→ Updates mock_simulator.chamber_targets[0] = 150 mbar
   
3. Start Test - Inlet valve opens
   └→ MockPressureSensor.simulate_filling(0, 150.0)
   
4. Pressure rises gradually
   └→ 0 → 15 → 30 → 45 → ... → 150 mbar
   
5. Reaches target
   └→ Pressure holds at 150 ±0.5 mbar
   
6. Test completes
   └→ Outlet valve opens, pressure falls to 0
```

---

## 🧪 Test It

### **1. Start Application**

```bash
python -m multi_chamber_test.main --test --debug
```

### **2. Expected Startup Logs**

```
INFO:MainWindow:TEST MODE: Using MockPressureSensor
INFO:MainWindow:TEST MODE: Initializing MockTestSimulator with TestManager
INFO:MockTestSimulator:Mock Test Simulator initialized
INFO:MockTestSimulator:Mock test simulation started
INFO:MainWindow:Mock simulator will read targets from TestManager chamber states
```

### **3. Load Reference**

In the UI:
- Go to Main tab
- Type: `EBA0` or `EBA000001`
- Press Enter

**Expected log:**
```
INFO:TestManager:Test mode set to reference with reference EBA0
INFO:MainTab:Barcode EBA0 loaded successfully
```

### **4. Start Test**

Click "Start Test" button

**Watch the pressure gauges:**
```
Time    Chamber 1    Chamber 2    Chamber 3
0s      0 mbar       0 mbar       0 mbar
2s      30 mbar      30 mbar      30 mbar
4s      60 mbar      60 mbar      60 mbar
6s      90 mbar      90 mbar      90 mbar
8s      120 mbar     120 mbar     120 mbar
10s     150 mbar     150 mbar     150 mbar   ← Target reached!
12-90s  150 ±1 mbar  150 ±1 mbar  150 ±1 mbar  ← Holding with noise
```

### **5. Test Completion**

After test duration (e.g., 90 seconds):
```
90s    0 mbar       0 mbar       0 mbar   ← Emptied
✅ Test completed successfully
```

---

## 📊 Simulation Parameters

Located in `hardware/mock_pressure_sensor.py`:

```python
class MockPressureSensor:
    def __init__(self, ...):
        # Simulation parameters
        self.pressure_rise_rate = 15.0  # mbar per second (filling)
        self.pressure_fall_rate = 20.0  # mbar per second (emptying)
        self.noise_level = 0.5          # ±0.5 mbar random noise
```

### **Adjust for Different Behavior:**

**Faster Filling:**
```python
self.pressure_rise_rate = 25.0  # Reaches 150 mbar in 6 seconds
```

**Slower Filling:**
```python
self.pressure_rise_rate = 10.0  # Reaches 150 mbar in 15 seconds
```

**More Realistic Noise:**
```python
self.noise_level = 1.0  # ±1 mbar variation
```

---

## 🔍 Debug Logs

### **Target Update Logs**

When reference is loaded and target changes:

```
DEBUG:MockTestSimulator:Updated chamber 0 target to 150.0 mbar
DEBUG:MockTestSimulator:Updated chamber 1 target to 150.0 mbar
DEBUG:MockTestSimulator:Updated chamber 2 target to 150.0 mbar
```

### **Pressure Simulation Logs**

```
DEBUG:MockPressureSensor:Simulating filling chamber 0 to 150.0 mbar
DEBUG:MockPressureSensor:Chamber 0 holding at 150.0 mbar
DEBUG:MockPressureSensor:Simulating emptying chamber 0
```

---

## 🎯 Different Test Scenarios

### **Scenario 1: Different Targets Per Chamber**

Create reference with:
- Chamber 1: 100 mbar
- Chamber 2: 150 mbar
- Chamber 3: 200 mbar

**Result:** Mock pressures move to different targets!

### **Scenario 2: Disabled Chamber**

Create reference with:
- Chamber 1: Enabled, 150 mbar
- Chamber 2: Disabled
- Chamber 3: Enabled, 150 mbar

**Result:** Chamber 2 stays at 0, others fill to 150 mbar

### **Scenario 3: Quick Test**

Create reference with:
- Test duration: 30 seconds
- All chambers: 100 mbar

**Result:** Fills to 100 mbar in 7 seconds, holds for 21 seconds, empties

---

## 🐛 Troubleshooting

### **Problem: Pressure doesn't move**

**Check:**
1. Test started? (Start Test button clicked)
2. Valves opening? (Check valve controller logs)
3. Simulator running?
   ```
   INFO:MockTestSimulator:Mock test simulation started
   ```

### **Problem: Pressure moves to wrong target**

**Check reference loaded:**
```bash
# Look for this in logs:
INFO:TestManager:Test mode set to reference with reference EBA0
```

**Verify target in debug logs:**
```bash
python -m multi_chamber_test.main --test --debug 2>&1 | grep "target"
```

### **Problem: Pressure moves too fast/slow**

**Adjust rates** in `hardware/mock_pressure_sensor.py`:
```python
self.pressure_rise_rate = 15.0  # Change this value
```

---

## ✅ Verification Checklist

Before testing:
- [x] Started with `--test` flag
- [x] MockTestSimulator initialized with TestManager
- [x] Reference loaded successfully
- [x] Target pressures visible in chamber config

During test:
- [x] Pressure starts at 0
- [x] Pressure rises gradually (not instant)
- [x] Pressure reaches target (e.g., 150 mbar)
- [x] Pressure holds with small noise
- [x] Test completes successfully

---

## 📝 Code Changes

### **Files Modified:**

1. **`hardware/mock_test_simulator.py`**
   - Added `test_manager` parameter to `__init__`
   - Added target reading from `chamber_states`
   - Updates targets dynamically every 100ms

2. **`ui/main_window.py`**
   - Pass `test_manager` to `MockTestSimulator`
   - Log message: "Mock simulator will read targets from TestManager chamber states"

### **How Targets Flow:**

```
Reference → TestManager.chamber_states[].pressure_target
              ↓
          MockTestSimulator reads every 100ms
              ↓
          chamber_targets[] updated
              ↓
          MockPressureSensor.simulate_filling(chamber, target)
              ↓
          Pressure moves gradually to target
```

---

## 🎉 Summary

✅ **Mock pressure now moves to target correctly!**

**Features:**
- Reads targets from TestManager chamber states
- Gradual pressure rise/fall (realistic)
- Random noise (simulates real sensor)
- Updates targets automatically when reference loaded
- Works for all 3 chambers independently

**Perfect for:**
- Testing the complete application flow
- Debugging test logic
- Training operators
- Demonstrations
- Development without hardware

**Try it now:**
```bash
python -m multi_chamber_test.main --test --debug
# Load EBA0, Start Test, Watch pressure rise to 150 mbar! 🚀
```



