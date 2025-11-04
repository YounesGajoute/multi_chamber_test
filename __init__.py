# Multi-Chamber Test Application
# Printer auto-detection hook

try:
    import sys
    import os
    
    # Add parent directory to path to find printer_helper
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if parent_dir not in sys.path:
        sys.path.append(parent_dir)
    
    # Try to import printer helper
    import printer_helper
    print("Printer helper module loaded")
except Exception as e:
    print(f"Note: Printer helper not loaded: {e}")
