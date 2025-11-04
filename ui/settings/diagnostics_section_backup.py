#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Diagnostics Section module for the Multi-Chamber Test application.

This module provides the DiagnosticsSection class that implements system
diagnostic features focusing on valve testing and physical controls testing.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
import threading
import time
import weakref
import queue
from typing import Dict, Any, List, Optional, Callable, Union, Tuple

from multi_chamber_test.config.constants import UI_COLORS, UI_FONTS, GPIO_PINS
from multi_chamber_test.hardware.valve_controller import ValveController
from multi_chamber_test.hardware.physical_controls import PhysicalControls
from multi_chamber_test.hardware.gpio_manager import GPIOManager
from multi_chamber_test.ui.settings.base_section import BaseSection


class DiagnosticsSection(BaseSection):
    """
    Diagnostics interface section for valve and physical controls testing.
    
    This class implements diagnostic features for valve controllers and
    physical controls (buttons and LEDs) with individual valve control buttons.
    """
    
    def __init__(self, parent, master_tab, valve_controller=None, physical_controls=None, gpio_manager=None):
        """
        Initialize the DiagnosticsSection with parent frame and hardware components.
        
        Args:
            parent: Parent frame to contain the section
            master_tab: Master tab controlling this section
            valve_controller: Optional ValveController instance for valve tests
            physical_controls: Optional PhysicalControls instance for button/LED tests
            gpio_manager: Optional GPIOManager for GPIO testing
        """
        super().__init__(parent, master_tab, "Diagnostics & Testing")
        
        # Store hardware components (with weak references to avoid circular references)
        self.valve_controller = weakref.proxy(valve_controller) if valve_controller else None
        self.physical_controls = weakref.proxy(physical_controls) if physical_controls else None
        self.gpio_manager = weakref.proxy(gpio_manager) if gpio_manager else None
        
        # Status variables
        self.valve_status = tk.StringVar(value="Ready")
        self.controls_status = tk.StringVar(value="Ready")
        self.button_test_status = tk.StringVar(value="Ready")
        
        # Thread management
        self._monitoring_active = False
        self._monitoring_thread = None
        self._ui_update_queue = queue.Queue()
        self._button_test_active = False
        
        # LED state indicators
        self.start_led_state = tk.StringVar(value="OFF")
        self.stop_led_state = tk.StringVar(value="OFF")
        self.status_led_state = tk.StringVar(value="OFF")
        
        # Valve activation tracking
        self._valve_activation_threads = {}
        
        # Build the interface
        self._build_interface()
        
    def _build_interface(self):
        """Build the diagnostic section interface."""
        # Main container with scrolling
        self.scrollable_frame = ttk.Frame(self.content_frame)
        self.scrollable_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Valve testing card
        self._build_valve_test_card()
        
        # Physical controls testing card
        self._build_physical_controls_test_card()

    def _build_valve_test_card(self):
        """Build the valve testing card with individual valve buttons."""
        card = ttk.LabelFrame(self.scrollable_frame, text="Valve Controller Test")
        card.pack(fill=tk.X, pady=(0, 10))
        
        test_frame = ttk.Frame(card, padding=10)
        test_frame.pack(fill=tk.X)
        
        if not self.valve_controller:
            ttk.Label(
                test_frame,
                text="Valve Controller not available",
                foreground=UI_COLORS.get("ERROR", "red")
            ).pack(pady=10)
            return
        
        # Status display
        ttk.Label(test_frame, text="Status:").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        ttk.Label(test_frame, textvariable=self.valve_status, width=30).grid(row=0, column=1, columnspan=3, sticky="w", pady=5)
        
        # Individual valve control grid
        valve_frame = ttk.LabelFrame(test_frame, text="Individual Valve Control (50ms pulse)")
        valve_frame.grid(row=1, column=0, columnspan=4, sticky="ew", pady=10, padx=5)
        
        # Headers
        ttk.Label(valve_frame, text="Chamber", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=0, padx=10, pady=5)
        ttk.Label(valve_frame, text="Inlet Valve", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=1, padx=10, pady=5)
        ttk.Label(valve_frame, text="Outlet Valve", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=2, padx=10, pady=5)
        ttk.Label(valve_frame, text="Empty Valve", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=3, padx=10, pady=5)
        
        # Create buttons for each chamber and valve type
        for chamber in range(3):
            # Chamber label
            ttk.Label(valve_frame, text=f"Chamber {chamber + 1}").grid(row=chamber + 1, column=0, padx=10, pady=5)
            
            # Inlet valve button
            inlet_btn = ttk.Button(
                valve_frame, 
                text="Pulse Inlet",
                command=lambda c=chamber: self._pulse_valve(c, "inlet"),
                width=12
            )
            inlet_btn.grid(row=chamber + 1, column=1, padx=5, pady=5)
            
            # Outlet valve button
            outlet_btn = ttk.Button(
                valve_frame, 
                text="Pulse Outlet",
                command=lambda c=chamber: self._pulse_valve(c, "outlet"),
                width=12
            )
            outlet_btn.grid(row=chamber + 1, column=2, padx=5, pady=5)
            
            # Empty valve button
            empty_btn = ttk.Button(
                valve_frame, 
                text="Pulse Empty",
                command=lambda c=chamber: self._pulse_valve(c, "empty"),
                width=12
            )
            empty_btn.grid(row=chamber + 1, column=3, padx=5, pady=5)
        
        # Control buttons
        control_frame = ttk.Frame(valve_frame)
        control_frame.grid(row=4, column=0, columnspan=4, pady=15)
        
        ttk.Button(control_frame, text="Close All Valves", command=self._close_all_valves, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Emergency Stop", command=self._emergency_stop, width=15).pack(side=tk.LEFT, padx=5)
        
    def _build_physical_controls_test_card(self):
        """Build the physical controls testing card with LED testing and button state indicators."""
        card = ttk.LabelFrame(self.scrollable_frame, text="Physical Controls Test")
        card.pack(fill=tk.X, pady=(0, 10))
        
        test_frame = ttk.Frame(card, padding=10)
        test_frame.pack(fill=tk.X)
        
        if not self.physical_controls:
            ttk.Label(
                test_frame,
                text="Physical Controls not available",
                foreground=UI_COLORS.get("ERROR", "red")
            ).pack(pady=10)
            return
        
        # Status display
        ttk.Label(test_frame, text="Status:").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        ttk.Label(test_frame, textvariable=self.controls_status, width=30).grid(row=0, column=1, columnspan=3, sticky="w", pady=5)
        
        # LED Testing Section
        led_frame = ttk.LabelFrame(test_frame, text="LED Testing & Status")
        led_frame.grid(row=1, column=0, columnspan=4, sticky="ew", pady=10)
        
        # LED Status Headers
        ttk.Label(led_frame, text="LED", font=("TkDefaultFont", 9, "bold")).grid(row=0, column=0, padx=10, pady=5)
        ttk.Label(led_frame, text="State", font=("TkDefaultFont", 9, "bold")).grid(row=0, column=1, padx=10, pady=5)
        ttk.Label(led_frame, text="Test Control", font=("TkDefaultFont", 9, "bold")).grid(row=0, column=2, padx=10, pady=5)
        
        # Start LED
        ttk.Label(led_frame, text="Start LED:").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        self.start_led_label = ttk.Label(led_frame, textvariable=self.start_led_state, width=8, 
                                        foreground="red", font=("TkDefaultFont", 9, "bold"))
        self.start_led_label.grid(row=1, column=1, padx=10, pady=5)
        ttk.Button(led_frame, text="Toggle Start LED", 
                  command=self._toggle_start_led, width=15).grid(row=1, column=2, padx=10, pady=5)
        
        # Stop LED
        ttk.Label(led_frame, text="Stop LED:").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        self.stop_led_label = ttk.Label(led_frame, textvariable=self.stop_led_state, width=8, 
                                       foreground="red", font=("TkDefaultFont", 9, "bold"))
        self.stop_led_label.grid(row=2, column=1, padx=10, pady=5)
        ttk.Button(led_frame, text="Toggle Stop LED", 
                  command=self._toggle_stop_led, width=15).grid(row=2, column=2, padx=10, pady=5)
        
        # Status LED
        ttk.Label(led_frame, text="Status LED:").grid(row=3, column=0, sticky="w", padx=10, pady=5)
        self.status_led_label = ttk.Label(led_frame, textvariable=self.status_led_state, width=8, 
                                         foreground="red", font=("TkDefaultFont", 9, "bold"))
        self.status_led_label.grid(row=3, column=1, padx=10, pady=5)
        
        # Status LED mode selection
        self.status_led_mode = tk.StringVar(value="off")
        status_combo = ttk.Combobox(
            led_frame, textvariable=self.status_led_mode,
            values=["off", "solid", "blink-slow", "blink-fast"], 
            state="readonly", width=12
        )
        status_combo.grid(row=3, column=2, padx=10, pady=5)
        status_combo.bind("<<ComboboxSelected>>", self._change_status_led)
        
        # LED Test Buttons
        led_button_frame = ttk.Frame(led_frame)
        led_button_frame.grid(row=4, column=0, columnspan=3, pady=10)
        
        ttk.Button(led_button_frame, text="Test All LEDs", command=self._test_all_leds, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(led_button_frame, text="Turn Off All LEDs", command=self._turn_off_all_leds, width=15).pack(side=tk.LEFT, padx=5)
        
        # Button Testing Section
        button_frame = ttk.LabelFrame(test_frame, text="Button Testing & Status")
        button_frame.grid(row=2, column=0, columnspan=4, sticky="ew", pady=10)
        
        # Button Status Headers
        ttk.Label(button_frame, text="Button", font=("TkDefaultFont", 9, "bold")).grid(row=0, column=0, padx=10, pady=5)
        ttk.Label(button_frame, text="State", font=("TkDefaultFont", 9, "bold")).grid(row=0, column=1, padx=10, pady=5)
        ttk.Label(button_frame, text="Test Control", font=("TkDefaultFont", 9, "bold")).grid(row=0, column=2, padx=10, pady=5)
        
        # Start Button - indicator only shows color state
        ttk.Label(button_frame, text="Start Button:").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        self.start_button_indicator = tk.Label(button_frame, text="?", width=3, height=1,
                                              foreground="gray", font=("TkDefaultFont", 16, "bold"))
        self.start_button_indicator.grid(row=1, column=1, padx=10, pady=5)
        
        # Stop Button - indicator only shows color state
        ttk.Label(button_frame, text="Stop Button:").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        self.stop_button_indicator = tk.Label(button_frame, text="?", width=3, height=1,
                                             foreground="gray", font=("TkDefaultFont", 16, "bold"))
        self.stop_button_indicator.grid(row=2, column=1, padx=10, pady=5)
        
        # Button test controls
        ttk.Label(button_frame, text="Button Test Status:").grid(row=3, column=0, sticky="w", padx=10, pady=5)
        ttk.Label(button_frame, textvariable=self.button_test_status, width=25).grid(row=3, column=1, columnspan=2, sticky="w", padx=10, pady=5)
        
        button_test_frame = ttk.Frame(button_frame)
        button_test_frame.grid(row=4, column=0, columnspan=3, pady=10)
        
        ttk.Button(button_test_frame, text="Start Button Test", command=self._start_button_test, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_test_frame, text="Stop Button Test", command=self._stop_button_test, width=15).pack(side=tk.LEFT, padx=5)
        
    def _build_resource_monitor_card(self):
        """Build the resource monitoring card."""
        card = ttk.LabelFrame(self.scrollable_frame, text="System Resources")
        card.pack(fill=tk.X, pady=(0, 10))
        
        monitor_frame = ttk.Frame(card, padding=10)
        monitor_frame.pack(fill=tk.X)
        
        # System load
        ttk.Label(monitor_frame, text="CPU Usage:").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        ttk.Label(monitor_frame, textvariable=self.system_load, width=25).grid(row=0, column=1, sticky="w", pady=5)
        
        # Memory usage
        ttk.Label(monitor_frame, text="Memory Usage:").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        ttk.Label(monitor_frame, textvariable=self.memory_usage, width=25).grid(row=1, column=1, sticky="w", pady=5)
        
        # Disk usage
        ttk.Label(monitor_frame, text="Disk Usage:").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=5)
        ttk.Label(monitor_frame, textvariable=self.disk_usage, width=25).grid(row=2, column=1, sticky="w", pady=5)
        
        # Update button
        ttk.Button(monitor_frame, text="Update Resources", command=self._update_resource_monitor, width=15).grid(row=0, column=2, rowspan=3, padx=20, pady=5)
    
    # Valve control methods
    def _pulse_valve(self, chamber: int, valve_type: str):
        """Pulse a specific valve for 50ms."""
        if not self.valve_controller:
            self.valve_status.set("Valve controller not available")
            return
        
        # Check if valve is already being activated
        valve_key = f"{chamber}_{valve_type}"
        if valve_key in self._valve_activation_threads:
            self.valve_status.set(f"Valve {valve_type} in chamber {chamber + 1} is already active")
            return
        
        # Start activation in background thread
        thread = threading.Thread(
            target=self._valve_activation_worker,
            args=(chamber, valve_type, valve_key),
            daemon=True
        )
        self._valve_activation_threads[valve_key] = thread
        thread.start()
    
    def _valve_activation_worker(self, chamber: int, valve_type: str, valve_key: str):
        """Worker thread for valve activation."""
        try:
            self._update_ui(lambda: self.valve_status.set(f"Activating {valve_type} valve in chamber {chamber + 1}..."))
            
            # Activate valve
            success = False
            if valve_type == "inlet":
                success = self.valve_controller.set_inlet_valve(chamber, True)
            elif valve_type == "outlet":
                success = self.valve_controller.set_outlet_valve(chamber, True)
            elif valve_type == "empty":
                success = self.valve_controller.set_empty_valve(chamber, True)
            
            if not success:
                self._update_ui(lambda: self.valve_status.set(f"Failed to activate {valve_type} valve in chamber {chamber + 1}"))
                return
            
            # Wait 50ms
            time.sleep(0.05)
            
            # Deactivate valve
            if valve_type == "inlet":
                self.valve_controller.set_inlet_valve(chamber, False)
            elif valve_type == "outlet":
                self.valve_controller.set_outlet_valve(chamber, False)
            elif valve_type == "empty":
                self.valve_controller.set_empty_valve(chamber, False)
            
            self._update_ui(lambda: self.valve_status.set(f"Pulsed {valve_type} valve in chamber {chamber + 1} for 50ms"))
            
        except Exception as e:
            self._update_ui(lambda: self.valve_status.set(f"Error pulsing valve: {str(e)}"))
        finally:
            # Remove from active threads
            if valve_key in self._valve_activation_threads:
                del self._valve_activation_threads[valve_key]
    
    def _close_all_valves(self):
        """Close all valves immediately."""
        try:
            if not self.valve_controller:
                self.valve_status.set("Valve controller not available")
                return
            
            success = self.valve_controller.all_valves_closed()
            if success:
                self.valve_status.set("All valves closed")
            else:
                self.valve_status.set("Failed to close all valves")
                
        except Exception as e:
            self.valve_status.set(f"Error closing valves: {str(e)}")
    
    def _emergency_stop(self):
        """Emergency stop - close all valves and stop all operations."""
        # Stop all valve activation threads
        self._valve_activation_threads.clear()
        
        # Close all valves
        self._close_all_valves()
        
        # Stop button test if running
        if self._button_test_active:
            self._stop_button_test()
        
        self.valve_status.set("EMERGENCY STOP - All operations halted")
    
    # Physical controls methods
    def _toggle_start_led(self):
        """Toggle the start LED."""
        try:
            if not self.physical_controls:
                self.controls_status.set("Physical controls not available")
                return
            
            current_state = self.start_led_state.get() == "ON"
            new_state = not current_state
            
            success = self.physical_controls.set_start_button_enabled(new_state)
            
            if success:
                state_text = "ON" if new_state else "OFF"
                self.start_led_state.set(state_text)
                self._update_led_color(self.start_led_label, new_state)
                self.controls_status.set(f"Start LED turned {state_text}")
            else:
                self.controls_status.set("Failed to toggle start LED")
                
        except Exception as e:
            self.controls_status.set(f"Error toggling start LED: {str(e)}")
    
    def _toggle_stop_led(self):
        """Toggle the stop LED."""
        try:
            if not self.physical_controls:
                self.controls_status.set("Physical controls not available")
                return
            
            current_state = self.stop_led_state.get() == "ON"
            new_state = not current_state
            
            success = self.physical_controls.set_stop_button_enabled(new_state)
            
            if success:
                state_text = "ON" if new_state else "OFF"
                self.stop_led_state.set(state_text)
                self._update_led_color(self.stop_led_label, new_state)
                self.controls_status.set(f"Stop LED turned {state_text}")
            else:
                self.controls_status.set("Failed to toggle stop LED")
                
        except Exception as e:
            self.controls_status.set(f"Error toggling stop LED: {str(e)}")
    
    def _change_status_led(self, event=None):
        """Change status LED mode."""
        try:
            if not self.physical_controls:
                self.controls_status.set("Physical controls not available")
                return
            
            mode = self.status_led_mode.get()
            led_mode = None if mode == "off" else mode
            
            success = self.physical_controls.set_status_led(led_mode)
            
            if success:
                state_text = mode.upper()
                self.status_led_state.set(state_text)
                self._update_led_color(self.status_led_label, mode != "off")
                self.controls_status.set(f"Status LED set to: {mode}")
            else:
                self.controls_status.set("Failed to control status LED")
                
        except Exception as e:
            self.controls_status.set(f"Error controlling status LED: {str(e)}")
    
    def _update_led_color(self, label_widget, is_on: bool):
        """Update LED label color based on state."""
        if is_on:
            label_widget.config(foreground="green")
        else:
            label_widget.config(foreground="red")
    
    def _test_all_leds(self):
        """Test all LEDs in sequence."""
        threading.Thread(target=self._test_all_leds_worker, daemon=True).start()
    
    def _test_all_leds_worker(self):
        """Worker thread for LED testing."""
        try:
            if not self.physical_controls:
                self._update_ui(lambda: self.controls_status.set("Physical controls not available"))
                return
            
            self._update_ui(lambda: self.controls_status.set("Testing all LEDs..."))
            
            # Test start LED
            self._update_ui(lambda: self.controls_status.set("Testing start LED..."))
            self.physical_controls.set_start_button_enabled(True)
            self._update_ui(lambda: (self.start_led_state.set("ON"), self._update_led_color(self.start_led_label, True)))
            time.sleep(1.0)
            
            self.physical_controls.set_start_button_enabled(False)
            self._update_ui(lambda: (self.start_led_state.set("OFF"), self._update_led_color(self.start_led_label, False)))
            time.sleep(0.5)
            
            # Test stop LED
            self._update_ui(lambda: self.controls_status.set("Testing stop LED..."))
            self.physical_controls.set_stop_button_enabled(True)
            self._update_ui(lambda: (self.stop_led_state.set("ON"), self._update_led_color(self.stop_led_label, True)))
            time.sleep(1.0)
            
            self.physical_controls.set_stop_button_enabled(False)
            self._update_ui(lambda: (self.stop_led_state.set("OFF"), self._update_led_color(self.stop_led_label, False)))
            time.sleep(0.5)
            
            # Test status LED modes
            for mode in ["solid", "blink-fast", "blink-slow"]:
                self._update_ui(lambda m=mode: self.controls_status.set(f"Testing status LED: {m}"))
                self.physical_controls.set_status_led(mode)
                self._update_ui(lambda m=mode: (self.status_led_state.set(m.upper()), self._update_led_color(self.status_led_label, True)))
                time.sleep(2.0)
            
            # Turn off status LED
            self.physical_controls.set_status_led(None)
            self._update_ui(lambda: (self.status_led_state.set("OFF"), self._update_led_color(self.status_led_label, False)))
            self._update_ui(lambda: self.status_led_mode.set("off"))
            
            self._update_ui(lambda: self.controls_status.set("LED test completed successfully"))
            
        except Exception as e:
            self._update_ui(lambda: self.controls_status.set(f"LED test error: {str(e)}"))
    
    def _turn_off_all_leds(self):
        """Turn off all LEDs."""
        try:
            if not self.physical_controls:
                self.controls_status.set("Physical controls not available")
                return
            
            # Turn off all LEDs
            self.physical_controls.set_start_button_enabled(False)
            self.physical_controls.set_stop_button_enabled(False)
            self.physical_controls.set_status_led(None)
            
            # Update UI state
            self.start_led_state.set("OFF")
            self.stop_led_state.set("OFF")
            self.status_led_state.set("OFF")
            self.status_led_mode.set("off")
            
            # Update colors
            self._update_led_color(self.start_led_label, False)
            self._update_led_color(self.stop_led_label, False)
            self._update_led_color(self.status_led_label, False)
            
            self.controls_status.set("All LEDs turned off")
            
        except Exception as e:
            self.controls_status.set(f"Error turning off LEDs: {str(e)}")
    
    def _start_button_test(self):
        """Start button monitoring test."""
        if self._button_test_active:
            self.button_test_status.set("Button test already running")
            return
        
        if not self.physical_controls:
            self.button_test_status.set("Physical controls not available")
            return
        
        self._button_test_active = True
        self.button_test_status.set("Button test active - Press start or stop button")
        
        # Register test callbacks
        self.physical_controls.register_start_callback(self._on_start_button_pressed)
        self.physical_controls.register_stop_callback(self._on_stop_button_pressed)
        
        # Enable button monitoring
        self.physical_controls.set_start_button_enabled(True)
        self.physical_controls.set_stop_button_enabled(True)
    
    def _stop_button_test(self):
        """Stop button monitoring test."""
        if not self._button_test_active:
            return
        
        self._button_test_active = False
        self.button_test_status.set("Button test stopped")
        
        # Reset button indicators to gray
        self.start_button_indicator.config(foreground="gray")
        self.stop_button_indicator.config(foreground="gray")
        
        if self.physical_controls:
            # Clear callbacks by registering empty functions
            self.physical_controls.register_start_callback(lambda: None)
            self.physical_controls.register_stop_callback(lambda: None)
            
            # Turn off button LEDs
            self.physical_controls.set_start_button_enabled(False)
            self.physical_controls.set_stop_button_enabled(False)
    
    def _on_start_button_pressed(self):
        """Handle start button press during test."""
        if self._button_test_active:
            self._update_ui(lambda: (
                self.start_button_indicator.config(foreground="green"),
                self.button_test_status.set("START button pressed!")
            ))
            
            # Reset after delay
            def reset_state():
                time.sleep(0.5)
                if self._button_test_active:
                    self._update_ui(lambda: self.start_button_indicator.config(foreground="gray"))
            
            threading.Thread(target=reset_state, daemon=True).start()
    
    def _on_stop_button_pressed(self):
        """Handle stop button press during test."""
        if self._button_test_active:
            self._update_ui(lambda: (
                self.stop_button_indicator.config(foreground="green"),
                self.button_test_status.set("STOP button pressed!")
            ))
            
            # Reset after delay
            def reset_state():
                time.sleep(0.5)
                if self._button_test_active:
                    self._update_ui(lambda: self.stop_button_indicator.config(foreground="gray"))
            
            threading.Thread(target=reset_state, daemon=True).start()