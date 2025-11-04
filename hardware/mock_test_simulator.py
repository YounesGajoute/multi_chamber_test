#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Mock Test Simulator for the Multi-Chamber Test application.

This module coordinates mock hardware components to simulate realistic test cycles.
It connects valve operations with pressure sensor responses.
"""

import logging
import threading
import time
from typing import Optional

class MockTestSimulator:
    """
    Coordinator for mock hardware components during test simulation.
    
    Monitors valve states and adjusts mock pressure sensor readings accordingly:
    - Inlet valve open → pressure rises to target
    - Outlet valve open → pressure falls to 0
    - All valves closed → pressure holds
    
    Reads target pressures from TestManager chamber states.
    """
    
    def __init__(self, valve_controller, pressure_sensor, test_manager=None):
        """
        Initialize the mock test simulator.
        
        Args:
            valve_controller: ValveController instance
            pressure_sensor: MockPressureSensor instance
            test_manager: TestManager instance (optional, for reading targets)
        """
        self.logger = logging.getLogger('MockTestSimulator')
        self._setup_logger()
        
        self.valve_controller = valve_controller
        self.pressure_sensor = pressure_sensor
        self.test_manager = test_manager
        
        # Simulation control
        self.running = False
        self.simulation_thread = None
        self.update_interval = 0.1  # Update every 100ms
        
        # Chamber configurations (from settings/references)
        self.chamber_targets = [150.0, 150.0, 150.0]  # Default targets
        
        self.logger.info("Mock Test Simulator initialized")
    
    def _setup_logger(self):
        """Configure logging."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)  # INFO level to reduce spam
    
    def set_chamber_target(self, chamber_index: int, target: float):
        """
        Set target pressure for a chamber.
        
        Args:
            chamber_index: Chamber index (0-2)
            target: Target pressure in mbar
        """
        if 0 <= chamber_index < 3:
            self.chamber_targets[chamber_index] = target
            self.logger.debug(f"Chamber {chamber_index} target set to {target} mbar")
    
    def start(self):
        """Start the simulation thread."""
        if self.running:
            return
        
        self.running = True
        self.simulation_thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self.simulation_thread.start()
        self.logger.info("Mock test simulation started")
    
    def stop(self):
        """Stop the simulation thread."""
        self.running = False
        if self.simulation_thread:
            self.simulation_thread.join(timeout=1.0)
        self.logger.info("Mock test simulation stopped")
    
    def _simulation_loop(self):
        """Main simulation loop that updates pressure based on valve states."""
        while self.running:
            try:
                self._update_chamber_pressures()
                time.sleep(self.update_interval)
            except Exception as e:
                self.logger.error(f"Error in simulation loop: {e}")
    
    def _update_chamber_pressures(self):
        """Update pressure targets based on valve states and TestManager configuration."""
        # Update targets from TestManager if available
        if self.test_manager:
            try:
                for chamber_idx in range(3):
                    chamber_state = self.test_manager.chamber_states[chamber_idx]
                    if chamber_state.enabled:
                        # Update target from chamber configuration
                        target = chamber_state.pressure_target
                        if target != self.chamber_targets[chamber_idx]:
                            self.chamber_targets[chamber_idx] = target
                            self.logger.debug(f"Updated chamber {chamber_idx} target to {target} mbar")
            except Exception as e:
                # TestManager might not be fully initialized yet
                pass
        
        # Update pressure sensor based on valve states
        for chamber_idx in range(3):
            try:
                # Get valve states (this might fail if valves not initialized)
                inlet_state = self._get_valve_state('inlet', chamber_idx)
                outlet_state = self._get_valve_state('outlet', chamber_idx)
                
                # Determine target based on valve states
                if inlet_state:
                    # Inlet open → pressure should rise to target
                    target = self.chamber_targets[chamber_idx]
                    self.pressure_sensor.simulate_filling(chamber_idx, target)
                elif outlet_state:
                    # Outlet open → pressure should fall to 0
                    self.pressure_sensor.simulate_emptying(chamber_idx)
                else:
                    # All closed → hold current pressure
                    self.pressure_sensor.simulate_holding(chamber_idx)
                    
            except Exception as e:
                # Silently handle errors (valves might not be initialized yet)
                pass
    
    def _get_valve_state(self, valve_type: str, chamber_idx: int) -> bool:
        """
        Get the current state of a valve.
        
        Args:
            valve_type: 'inlet' or 'outlet'
            chamber_idx: Chamber index (0-2)
            
        Returns:
            bool: True if valve is open, False if closed
        """
        try:
            chamber_num = chamber_idx + 1  # Chamber numbers are 1-based
            
            if valve_type == 'inlet':
                valve_attr = f'chamber{chamber_num}_inlet_open'
            else:  # outlet
                valve_attr = f'chamber{chamber_num}_outlet_open'
            
            return getattr(self.valve_controller, valve_attr, False)
        except:
            return False

