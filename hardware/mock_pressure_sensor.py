#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Mock Pressure Sensor for the Multi-Chamber Test application.

This module provides a mock implementation of the PressureSensor class for
development and testing without hardware. It simulates realistic pressure
readings during test cycles.
"""

import logging
import time
import random
from typing import List, Optional

class MockPressureSensor:
    """
    Mock implementation of pressure sensor for development and testing.
    
    Simulates realistic pressure behavior during test cycles:
    - Gradual pressure increase during filling
    - Pressure hold at target
    - Gradual pressure decrease during emptying
    - Random noise to simulate real sensor behavior
    """
    
    def __init__(self, address: int = 0x48, bus_num: int = 1):
        """Initialize the MockPressureSensor."""
        self.logger = logging.getLogger('MockPressureSensor')
        self._setup_logger()
        
        # Configuration
        self.address = address
        self.bus_num = bus_num
        
        # Simulation state
        self.initialized = False
        self.chamber_pressures = [0.0, 0.0, 0.0]  # Current simulated pressures
        self.chamber_targets = [0.0, 0.0, 0.0]    # Target pressures
        self.chamber_offsets = [0.0, 0.0, 0.0]    # Calibration offsets
        
        # Simulation parameters
        self.pressure_rise_rate = 15.0  # mbar per second
        self.pressure_fall_rate = 20.0  # mbar per second
        self.noise_level = 0.5          # Random noise amplitude
        
        # Timing
        self.last_update_time = time.time()
        
        self.logger.info("Mock Pressure Sensor initialized (simulation mode)")
    
    def _setup_logger(self):
        """Configure logging."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    def ensure_initialized(self) -> bool:
        """
        Ensure sensor is initialized.
        
        Returns:
            bool: Always True for mock sensor
        """
        if not self.initialized:
            self.initialized = True
            self.logger.info("Mock pressure sensor initialized")
        return True
    
    def set_chamber_offset(self, chamber_index: int, offset: float):
        """
        Set calibration offset for a chamber.
        
        Args:
            chamber_index: Chamber index (0-2)
            offset: Offset in mbar
        """
        if 0 <= chamber_index < 3:
            self.chamber_offsets[chamber_index] = offset
            self.logger.info(f"Set chamber {chamber_index} offset to {offset} mbar")
    
    def get_chamber_offset(self, chamber_index: int) -> float:
        """
        Get the calibration offset for a specific chamber.
        
        Args:
            chamber_index: Index of the chamber (0-2)
            
        Returns:
            float: The offset value in mbar
        """
        if not 0 <= chamber_index <= 2:
            self.logger.error(f"Invalid chamber index: {chamber_index}. Must be 0-2.")
            return 0.0
            
        return self.chamber_offsets[chamber_index]
    
    def set_target_pressure(self, chamber_index: int, target: float):
        """
        Set target pressure for simulation.
        
        Args:
            chamber_index: Chamber index (0-2)
            target: Target pressure in mbar
        """
        if 0 <= chamber_index < 3:
            self.chamber_targets[chamber_index] = target
            self.logger.debug(f"Chamber {chamber_index} target set to {target} mbar")
    
    def _update_pressure_simulation(self):
        """Update simulated pressures based on elapsed time."""
        current_time = time.time()
        dt = current_time - self.last_update_time
        self.last_update_time = current_time
        
        for i in range(3):
            target = self.chamber_targets[i]
            current = self.chamber_pressures[i]
            
            if abs(target - current) > 1.0:  # More than 1 mbar difference
                if target > current:
                    # Pressure rising
                    change = self.pressure_rise_rate * dt
                    self.chamber_pressures[i] = min(current + change, target)
                else:
                    # Pressure falling
                    change = self.pressure_fall_rate * dt
                    self.chamber_pressures[i] = max(current - change, target)
            else:
                # Close to target, set directly
                self.chamber_pressures[i] = target
    
    def read_pressure(self, channel: int, apply_filter: bool = True) -> Optional[float]:
        """
        Read simulated pressure from a channel.
        
        Args:
            channel: Channel number (0-2 for chambers)
            apply_filter: Ignored in mock (for API compatibility)
            
        Returns:
            float: Simulated pressure in mbar with noise and offset
        """
        if not self.initialized:
            self.ensure_initialized()
        
        if channel < 0 or channel >= 3:
            return 0.0
        
        # Update simulation
        self._update_pressure_simulation()
        
        # Get base pressure
        pressure = self.chamber_pressures[channel]
        
        # Add random noise
        noise = random.uniform(-self.noise_level, self.noise_level)
        pressure += noise
        
        # Apply calibration offset
        pressure += self.chamber_offsets[channel]
        
        # Ensure non-negative
        pressure = max(0.0, pressure)
        
        return pressure
    
    def read_all_pressures(self, apply_filter: bool = True) -> List[Optional[float]]:
        """
        Read all chamber pressures.
        
        Args:
            apply_filter: Ignored in mock (for API compatibility)
            
        Returns:
            List of pressure readings
        """
        return [
            self.read_pressure(0, apply_filter),
            self.read_pressure(1, apply_filter),
            self.read_pressure(2, apply_filter)
        ]
    
    def read_voltage(self, channel: int) -> Optional[float]:
        """
        Read simulated voltage (for API compatibility).
        
        Args:
            channel: Channel number
            
        Returns:
            float: Simulated voltage
        """
        pressure = self.read_pressure(channel)
        if pressure is None:
            return None
        
        # Reverse engineer voltage from pressure (approximate)
        voltage = pressure / 1000.0  # Simplified conversion
        return voltage
    
    def reset_kalman_filter(self, channel: int):
        """Reset Kalman filter (no-op for mock)."""
        pass
    
    def reset_all_kalman_filters(self):
        """Reset all Kalman filters (no-op for mock)."""
        pass
    
    def set_conversion_parameters(self, offset: float, multiplier: float):
        """Set conversion parameters (no-op for mock)."""
        pass
    
    # Simulation control methods
    
    def simulate_filling(self, chamber_index: int, target_pressure: float):
        """
        Simulate chamber filling to target pressure.
        
        Args:
            chamber_index: Chamber to fill (0-2)
            target_pressure: Target pressure in mbar
        """
        self.set_target_pressure(chamber_index, target_pressure)
        self.logger.info(f"Simulating filling chamber {chamber_index} to {target_pressure} mbar")
    
    def simulate_holding(self, chamber_index: int):
        """
        Simulate holding current pressure.
        
        Args:
            chamber_index: Chamber to hold (0-2)
        """
        if 0 <= chamber_index < 3:
            current = self.chamber_pressures[chamber_index]
            self.set_target_pressure(chamber_index, current)
            self.logger.debug(f"Chamber {chamber_index} holding at {current} mbar")
    
    def simulate_emptying(self, chamber_index: int):
        """
        Simulate chamber emptying to 0.
        
        Args:
            chamber_index: Chamber to empty (0-2)
        """
        self.set_target_pressure(chamber_index, 0.0)
        self.logger.info(f"Simulating emptying chamber {chamber_index}")
    
    def set_instant_pressure(self, chamber_index: int, pressure: float):
        """
        Set pressure instantly (for testing).
        
        Args:
            chamber_index: Chamber index (0-2)
            pressure: Pressure in mbar
        """
        if 0 <= chamber_index < 3:
            self.chamber_pressures[chamber_index] = pressure
            self.chamber_targets[chamber_index] = pressure
            self.logger.debug(f"Chamber {chamber_index} pressure set to {pressure} mbar")

