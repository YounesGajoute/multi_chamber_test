# 🧪 Mock Test Cycle Guide

**Date:** October 31, 2025  
**Status:** ✅ Complete Mock Test System Implemented

---

## 📋 Overview

The Multi-Chamber Test application now includes a complete mock testing system that allows you to run full test cycles without any physical hardware. This is perfect for:

- **Development** - Test new features without hardware
- **Training** - Learn the system safely
- **Debugging** - Isolate software issues
- **Demonstrations** - Show system capabilities

---

## 🎯 Mock Components

### **1. MockGPIOManager** ✅
- Simulates all GPIO operations
- Tracks pin states
- No hardware required

### **2. MockPressureSensor** ✅
- Simulates realistic pressure readings
- Gradual pressure changes (rise/fall)
- Random noise like real sensors
- Responds to valve operations

### **3. MockTestSimulator** ✅
- Coordinates mock hardware
- Links valve states to pressure changes
- Runs in background thread
- Realistic test cycle simulation

---

## 🚀 How to Use Mock Test Mode

### **Start the Application**

```bash
# Start in test mode with mock hardware
python -m multi_chamber_test.main --test

# With debug logging to see simulation details
python -m multi_chamber_test.main --test --debug
```

### **Expected Startup Logs**

```
INFO:main:Running in TEST mode with mock hardware
INFO:MainWindow:TEST MODE: Using MockGPIOManager
INFO:MockGPIOManager:Mock GPIO initialized (no real hardware).
INFO:MainWindow:TEST MODE: Using MockPressureSensor
INFO:MockPressureSensor:Mock Pressure Sensor initialized (simulation mode)
INFO:MainWindow:TEST MODE: Initializing MockTestSimulator
INFO:MockTestSimulator:Mock Test Simulator initialized
INFO:MockTestSimulator:Mock test simulation started
```

---

## 🧪 Running a Mock Test Cycle

### **Step 1: Load a Reference**

1. Open the **Reference** tab
2. Create or select a test reference (e.g., `EBA0`)
3. Set test parameters:
   - Test duration: 90 seconds
   - Chamber 1: 150 mbar target
   - Chamber 2: 150 mbar target  
   - Chamber 3: 150 mbar target

### **Step 2: Scan/Enter Barcode**

1. Go to the **Main** tab
2. In the barcode field, type or scan:
   - Short format: `EBA0`
   - Sequential format: `EBA000001`
3. Press Enter

**Expected result:**
```
INFO:MainTab:Barcode EBA0 loaded successfully
```

### **Step 3: Start the Test**

1. Click the **Start Test** button
2. The mock system will simulate:
   - ✅ Valves opening
   - ✅ Pressure rising gradually
   - ✅ Reaching target pressure
   - ✅ Holding pressure
   - ✅ Test completion

### **Step 4: Watch the Simulation**

You'll see realistic behavior:

**Phase 1: Filling (0-30s)**
```
Chamber 1: 0 → 50 → 100 → 150 mbar
Chamber 2: 0 → 50 → 100 → 150 mbar
Chamber 3: 0 → 50 → 100 → 150 mbar
```

**Phase 2: Holding (30-90s)**
```
Chamber 1: 150 ±1 mbar (small noise)
Chamber 2: 150 ±1 mbar
Chamber 3: 150 ±1 mbar
```

**Phase 3: Complete**
```
✅ Test completed successfully
Results printed (mock)
```

---

## 📊 Mock Simulation Details

### **Pressure Simulation**

The MockPressureSensor simulates realistic pressure behavior:

| Valve State | Pressure Behavior | Rate |
|-------------|-------------------|------|
| **Inlet Open** | Rises to target | 15 mbar/sec |
| **Outlet Open** | Falls to 0 | 20 mbar/sec |
| **All Closed** | Holds current | ±0.5 mbar noise |

### **Timing**

```
Typical Test Timeline (90 seconds):
├─ 0-10s: Inlet valves open, pressure rising
├─ 10-85s: Pressure holding at target
└─ 85-90s: Outlet valves open, pressure falling
```

### **Random Noise**

- Amplitude: ±0.5 mbar
- Updates: Every 100ms
- Simulates real sensor jitter

---

## 🎛️ Mock System Configuration

### **Simulation Parameters**

Located in `hardware/mock_pressure_sensor.py`:

```python
# Adjust these for different simulation behavior
self.pressure_rise_rate = 15.0  # mbar per second
self.pressure_fall_rate = 20.0  # mbar per second
self.noise_level = 0.5          # Random noise amplitude
```

### **Update Frequency**

Located in `hardware/mock_test_simulator.py`:

```python
self.update_interval = 0.1  # Update every 100ms
```

---

## 🐛 Debugging Mock Tests

### **Enable Debug Logging**

```bash
python -m multi_chamber_test.main --test --debug 2>&1 | grep -E "Mock|Simul"
```

### **Check Simulation Status**

Look for these debug messages:

```
DEBUG:MockTestSimulator:Chamber 0 target set to 150.0 mbar
DEBUG:MockTestSimulator:Simulating filling chamber 0 to 150.0 mbar
DEBUG:MockTestSimulator:Chamber 0 holding at 150.0 mbar
```

### **Verify Pressure Updates**

```
DEBUG:MockPressureSensor:Chamber 0 pressure set to 150.0 mbar
```

---

## 🔧 Troubleshooting

### **Problem: No pressure changes during test**

**Check:**
1. Mock simulator started?
   ```
   INFO:MockTestSimulator:Mock test simulation started
   ```

2. Valve states updating?
   ```bash
   python -m multi_chamber_test.main --test --debug 2>&1 | grep "valve"
   ```

**Solution:**
- Restart application
- Check logs for errors

### **Problem: Pressure changes too fast/slow**

**Adjust** simulation rates in `mock_pressure_sensor.py`:

```python
self.pressure_rise_rate = 10.0  # Slower filling
self.pressure_fall_rate = 30.0  # Faster emptying
```

### **Problem: Test completes but shows errors**

**Normal** - Some mock components (printer, I2C) may show warnings:
```
WARNING:PrinterManager:No accessible printer device found
ERROR:PressureSensor:Failed to initialize ADC
```

These are **expected** in mock mode and don't affect testing.

---

## 📁 Mock System Files

| File | Purpose |
|------|---------|
| `hardware/mock_gpio_manager.py` | Mock GPIO operations |
| `hardware/mock_pressure_sensor.py` | Simulated pressure readings |
| `hardware/mock_test_simulator.py` | Coordinates mock hardware |
| `ui/main_window.py` | Integrates mock components |

---

## ✅ Verification Checklist

Before running mock tests, verify:

- [x] Started with `--test` flag
- [x] Saw "TEST MODE" messages in logs
- [x] MockGPIOManager initialized
- [x] MockPressureSensor initialized
- [x] MockTestSimulator started
- [x] Reference loaded successfully
- [x] Can start test without errors

---

## 🎯 Example Mock Test Session

```bash
# 1. Start application
python -m multi_chamber_test.main --test --debug

# Expected logs:
# INFO:main:Running in TEST mode with mock hardware
# INFO:MainWindow:TEST MODE: Using MockGPIOManager
# INFO:MainWindow:TEST MODE: Using MockPressureSensor
# INFO:MainWindow:TEST MODE: Initializing MockTestSimulator

# 2. In the UI:
#    - Go to Main tab
#    - Type "EBA0" in barcode field
#    - Press Enter
#    - Click "Start Test"

# 3. Watch the simulation:
#    - Pressure gauges fill gradually
#    - Values stabilize at target
#    - Test completes after duration

# 4. Check results:
#    - Go to Settings → History
#    - See completed test record
```

---

## 🚀 Advanced Usage

### **Instant Pressure Setting (Testing)**

```python
# In Python console or test script:
from multi_chamber_test.hardware.mock_pressure_sensor import MockPressureSensor

sensor = MockPressureSensor()
sensor.set_instant_pressure(0, 150.0)  # Chamber 0 to 150 mbar instantly
```

### **Custom Simulation Rates**

```python
from multi_chamber_test.hardware.mock_pressure_sensor import MockPressureSensor

sensor = MockPressureSensor()
sensor.pressure_rise_rate = 25.0  # Faster filling
sensor.pressure_fall_rate = 15.0  # Slower emptying
```

---

## 📝 Summary

The mock test system provides:

- ✅ **Complete hardware simulation** - No physical hardware needed
- ✅ **Realistic behavior** - Gradual pressure changes with noise
- ✅ **Full test cycles** - Start, run, complete tests
- ✅ **Safe development** - Test without risk to hardware
- ✅ **Easy debugging** - Comprehensive logging
- ✅ **Training-friendly** - Learn the system safely

**Perfect for development, testing, training, and demonstrations!** 🎉

