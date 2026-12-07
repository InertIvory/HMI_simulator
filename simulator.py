"""Deterministic training model. No hardware, network, PLC or OEM logic."""
from dataclasses import dataclass, field
from collections import deque
import math

RECIPES = {"B flute": 250, "C flute": 200, "Double wall": 140}
FAULTS = {
    "JAM": ("Paper jam", "TRIP", "Clear injected jam, then reset."),
    "STEAM": ("Low steam pressure", "TRIP", "Restore the simulated steam supply, then reset."),
    "DRIVE": ("Drive overload", "TRIP", "Remove injected overload, then reset."),
    "SENSOR": ("Web sensor failure", "TRIP", "Restore the simulated sensor, then reset."),
    "ESTOP": ("Emergency stop", "TRIP", "Release the simulated E-stop, then reset."),
    "HEAT": ("Temperature below training limit", "TRIP", "Allow simulated heating to recover, then reset."),
    "LOW_GLUE": ("Low starch level", "WARN", "Refill the simulated starch tank."),
}

@dataclass
class Simulation:
    recipe: str = "B flute"
    speed_sp: float = 180
    temperature_sp: float = 165
    steam_sp: float = 10
    glue_sp: float = 0.18
    steam: float = 10
    temperature: float = 158
    speed: float = 0
    load: float = 0
    glue_level: float = 85
    metres: float = 0
    time: float = 0
    commanded: bool = False
    steam_enabled: bool = True
    glue_enabled: bool = True
    estop: bool = False
    faults: set = field(default_factory=set)
    latched: set = field(default_factory=set)
    acknowledged: set = field(default_factory=set)
    events: list = field(default_factory=list)
    history: deque = field(default_factory=lambda: deque(maxlen=600))
    marker_count: int = 0
    marker_pulse: bool = False
    marker_until: float = 0
    next_marker: float = 50
    _last_sample: int = -1

    def __post_init__(self):
        self.log("SYSTEM", "Training station initialised")
        self.sample()

    def log(self, category, message):
        self.events.append({"Time (s)": round(self.time, 1), "Category": category, "Message": message})
        self.events = self.events[-300:]

    @property
    def active(self):
        result = set(self.faults)
        if self.estop:
            result.add("ESTOP")
        if self.glue_level <= 15:
            result.add("LOW_GLUE")
        if self.commanded and self.temperature < 135:
            result.add("HEAT")
        if self.commanded and self.steam < 5:
            result.add("STEAM")
        return result

    @property
    def permissives(self):
        return {
            "Emergency stop released": not self.estop,
            "No active trip fault": not any(FAULTS[c][1] == "TRIP" for c in self.active),
            "No latched trip": not self.latched,
            "Steam enabled": self.steam_enabled,
            "Steam pressure available": self.steam >= 5,
            "Temperature ready": self.temperature >= 135,
            "Starch enabled": self.glue_enabled,
            "Starch available": self.glue_level > 0,
        }

    @property
    def state(self):
        if self.estop: return "E-STOP"
        if self.latched: return "TRIPPED"
        if self.commanded: return "RUNNING" if self.speed > 0.5 else "STARTING"
        if self.speed > 0.5: return "STOPPING"
        return "READY" if all(self.permissives.values()) else "NOT READY"

    def check_alarms(self):
        before = set(self.latched)
        self.latched |= {c for c in self.active if FAULTS[c][1] == "TRIP"}
        for c in sorted(self.latched - before):
            self.acknowledged.discard(c)
            self.log("ALARM", FAULTS[c][0])
        if self.latched or self.estop:
            self.commanded = False
            self.marker_pulse = False

    def start(self):
        self.check_alarms()
        if not all(self.permissives.values()):
            self.log("REJECTED", "Start blocked by permissives")
            return False
        if not self.commanded:
            self.commanded = True
            self.log("COMMAND", "Start accepted")
        return True

    def stop(self):
        self.commanded = False
        self.marker_pulse = False
        self.log("COMMAND", "Normal stop requested")

    def emergency(self):
        self.estop = True
        self.log("COMMAND", "Simulated emergency stop pressed")
        self.check_alarms()

    def release(self):
        self.estop = False
        self.log("COMMAND", "Simulated emergency stop released; reset required")

    def reset(self):
        self.check_alarms()
        # A low-process trip cannot be reset until the process recovers.
        blocked = {c for c in self.active if FAULTS[c][1] == "TRIP"}
        if "HEAT" in self.latched and self.temperature < 135:
            blocked.add("HEAT")
        if "STEAM" in self.latched and self.steam < 5:
            blocked.add("STEAM")
        if blocked:
            self.log("REJECTED", "Reset blocked: fault still present")
            return False
        self.latched.clear()
        self.acknowledged.clear()
        self.commanded = False
        self.log("COMMAND", "Trip latch reset; manual start required")
        return True

    def ack(self):
        self.acknowledged.update(self.active | self.latched)
        self.log("COMMAND", "Visible alarms acknowledged (faults unchanged)")

    def inject(self, code):
        if code not in ("JAM", "STEAM", "DRIVE", "SENSOR"):
            raise ValueError(code)
        self.faults.add(code)
        self.log("TRAINING", f"Injected {FAULTS[code][0]}")
        self.check_alarms()

    def clear_faults(self):
        self.faults.clear()
        self.log("TRAINING", "Injected faults removed; trip latches retained")

    def refill(self):
        self.glue_level = 100
        self.acknowledged.discard("LOW_GLUE")
        self.log("TRAINING", "Starch tank refilled")

    def configure(self, recipe, speed, temperature, steam, glue, heating, glue_on):
        self.recipe = recipe
        self.speed_sp = max(0, min(float(speed), RECIPES[recipe]))
        self.temperature_sp = max(140, min(float(temperature), 180))
        self.steam_sp = max(6, min(float(steam), 12))
        self.glue_sp = max(0.08, min(float(glue), 0.30))
        self.steam_enabled, self.glue_enabled = heating, glue_on
        if self.commanded and not (heating and glue_on):
            self.stop()
            self.log("INTERLOCK", "Utility disabled: normal stop")

    @staticmethod
    def approach(value, target, tau, dt):
        return target + (value - target) * math.exp(-dt / tau)

    def advance(self, dt):
        # Fractional seconds, with a bounded step per calculation.
        remaining = max(0, min(float(dt), 30))
        while remaining > 1e-8:
            step = min(remaining, 0.25)
            self._advance_step(step)
            remaining -= step

    def _advance_step(self, dt):
        self.time += dt
        self.steam = self.approach(self.steam, self.steam_sp if self.steam_enabled and "STEAM" not in self.faults else 0, 2.5, dt)
        target_temp = 25 + (self.temperature_sp - 25) * min(1, self.steam / 7)
        if not self.steam_enabled:
            target_temp = 25
        self.temperature = self.approach(self.temperature, target_temp, 24, dt)
        self.check_alarms()
        goal = self.speed_sp if self.commanded else 0
        old_speed = self.speed
        rate = 22 if goal > self.speed else (100 if self.latched else 36)
        self.speed += max(-rate * dt, min(rate * dt, goal - self.speed))
        distance = (old_speed + self.speed) * 0.5 * dt / 60
        self.metres += distance
        self.load = 0 if self.speed < 0.1 else min(120, 16 + self.speed * 0.27 + (35 if "DRIVE" in self.faults else 0))
        if self.speed > 0 and self.glue_enabled:
            self.glue_level = max(0, self.glue_level - distance * self.glue_sp * 0.06)
        if self.commanded and self.glue_level <= 0:
            self.stop()
            self.log("INTERLOCK", "Simulated starch tank empty")
        if self.metres >= self.next_marker:
            while self.metres >= self.next_marker:
                self.next_marker += 50
                if "SENSOR" not in self.faults and self.commanded:
                    self.marker_count += 1
                    self.marker_until = self.time + 1.5
                    self.log("VISION", f"Yellow marker #{self.marker_count} detected")
        self.marker_pulse = self.time < self.marker_until and self.commanded and "SENSOR" not in self.faults
        if int(self.time) > self._last_sample:
            self.sample()

    def sample(self):
        self._last_sample = int(self.time)
        self.history.append({
            "Time (s)": round(self.time, 2), "Speed (m/min)": round(self.speed, 2),
            "Speed SP (m/min)": self.speed_sp, "Temperature (°C)": round(self.temperature, 2),
            "Temperature SP (°C)": self.temperature_sp, "Steam (bar)": round(self.steam, 2),
            "Drive load (%)": round(self.load, 2), "Starch (%)": round(self.glue_level, 2),
            "Board (m)": round(self.metres, 2), "Marker count": self.marker_count,
        })
