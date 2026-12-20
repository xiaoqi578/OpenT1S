# actuator_lib.py
# Actuator driver library for OpenT1S (GPIO, PWM, RMT stepper, Modbus RTU, OLED).

import time


class ActuatorBase:
    """Base interface for actuator drivers."""
    def on(self):
        raise NotImplementedError

    def off(self):
        raise NotImplementedError

    def set(self, value):
        raise NotImplementedError


# ---------------------------------------------------------------------
# A. Discrete GPIO Outputs
# ---------------------------------------------------------------------

class Relay(ActuatorBase):
    """Relay or contactor output over GPIO (defaults to active-low)."""
    def __init__(self, pin_obj, active_low=True):
        self.pin = pin_obj
        self.active_low = active_low
        # Safe power-on default: off
        self.off()

    def on(self):
        self.pin.value(0 if self.active_low else 1)

    def off(self):
        self.pin.value(1 if self.active_low else 0)

    def set(self, state):
        self.on() if state else self.off()

    def toggle(self):
        current = self.pin.value()
        self.pin.value(1 - current)

    def is_on(self):
        v = self.pin.value()
        return (v == 0) if self.active_low else (v == 1)


class SolenoidValve(ActuatorBase):
    """Solenoid valve control over GPIO."""
    def __init__(self, pin_obj, active_low=True):
        self.pin = pin_obj
        self.active_low = active_low
        self.off()

    def on(self):
        self.pin.value(0 if self.active_low else 1)

    def off(self):
        self.pin.value(1 if self.active_low else 0)

    def set(self, state):
        self.on() if state else self.off()


# class SSR(ActuatorBase):
#     """Solid-state relay output over GPIO."""
#     def __init__(self, pin_obj, active_high=True):
#         self.pin = pin_obj
#         self.active_high = active_high
#         self.off()
#     def on(self):
#         self.pin.value(1 if self.active_high else 0)
#     def off(self):
#         self.pin.value(0 if self.active_high else 1)
#     def set(self, state):
#         self.on() if state else self.off()


class TowerLight(ActuatorBase):
    """Multi-channel status stack light (red/yellow/green + buzzer)."""
    def __init__(self, pin_red=None, pin_yellow=None, pin_green=None, pin_buzzer=None, active_low=True):
        self.pins = {
            'red': pin_red,
            'yellow': pin_yellow,
            'green': pin_green,
            'buzzer': pin_buzzer,
        }
        self.active_low = active_low
        self.off()

    def _set_pin(self, pin, state):
        if pin:
            if self.active_low:
                pin.value(0 if state else 1)
            else:
                pin.value(1 if state else 0)

    def on(self):
        for p in self.pins.values():
            self._set_pin(p, True)

    def off(self):
        for p in self.pins.values():
            self._set_pin(p, False)

    def set(self, color, state=True):
        pin = self.pins.get(color)
        self._set_pin(pin, state)

    def alarm(self):
        self.off()
        self._set_pin(self.pins.get('red'), True)
        self._set_pin(self.pins.get('buzzer'), True)

    def normal(self):
        self.off()
        self._set_pin(self.pins.get('green'), True)

    def warning(self):
        self.off()
        self._set_pin(self.pins.get('yellow'), True)


# ---------------------------------------------------------------------
# B. PWM / Proportional Outputs
# ---------------------------------------------------------------------

class PWMFan(ActuatorBase):
    """PWM fan or pump speed controller (0-100%)."""
    def __init__(self, pwm_obj, min_duty=0, max_duty=1023):
        self.pwm = pwm_obj
        self.min_duty = min_duty
        self.max_duty = max_duty
        self.off()

    def on(self):
        self.pwm.duty(self.max_duty)

    def off(self):
        self.pwm.duty(0)

    def set(self, percent):
        percent = max(0, min(100, percent))
        duty = int(self.min_duty + (self.max_duty - self.min_duty) * percent / 100)
        self.pwm.duty(duty)

    def get_percent(self):
        d = self.pwm.duty()
        if self.max_duty == self.min_duty:
            return 0
        return int((d - self.min_duty) / (self.max_duty - self.min_duty) * 100)


# class PWMHeater(ActuatorBase):
#     """PWM heater duty-cycle control (0-100%)."""
#     def __init__(self, pwm_obj, max_duty=1023):
#         self.pwm = pwm_obj
#         self.max_duty = max_duty
#         self.off()
#     def on(self):
#         self.pwm.duty(self.max_duty)
#     def off(self):
#         self.pwm.duty(0)
#     def set(self, percent):
#         percent = max(0, min(100, percent))
#         self.pwm.duty(int(self.max_duty * percent / 100))


# class AnalogOutput(ActuatorBase):
#     """0-10V / 4-20 mA analog output via external DAC or filtered PWM."""
#     def __init__(self, pwm_obj, max_duty=1023):
#         self.pwm = pwm_obj
#         self.max_duty = max_duty
#         self.off()
#     def on(self):
#         self.pwm.duty(self.max_duty)
#     def off(self):
#         self.pwm.duty(0)
#     def set(self, percent):
#         percent = max(0, min(100, percent))
#         self.pwm.duty(int(self.max_duty * percent / 100))


# ---------------------------------------------------------------------
# C. Motion / Pulse Outputs
# ---------------------------------------------------------------------

class StepperController(ActuatorBase):
    """Hardware RMT pulse generator for step/dir stepper drivers."""
    def __init__(self, rmt_obj, pin_dir):
        self.rmt = rmt_obj
        self.dir = pin_dir
        self.off()

    def on(self):
        pass

    def off(self):
        pass

    def move(self, steps, direction=1):
        """Emit step pulses: direction=1 forward, 0 reverse."""
        self.dir.value(direction)
        pulse = (100, 100)
        try:
            self.rmt.write_pulses([pulse] * abs(steps), start=1)
        except Exception:
            pass


# class ServoMotor(ActuatorBase):
#     """Standard 50 Hz hobby servo (0-180 deg, 0.5-2.5 ms pulse width)."""
#     def __init__(self, pwm_obj):
#         self.pwm = pwm_obj
#         self.pwm.freq(50)
#         self.off()
#     def on(self):
#         self.set(90)
#     def off(self):
#         self.pwm.duty(0)
#     def set(self, angle):
#         angle = max(0, min(180, angle))
#         duty = int(26 + (128 - 26) * angle / 180)
#         self.pwm.duty(duty)


# ---------------------------------------------------------------------
# D. Bus-Level Actuators (UART / RS-485 / I2C)
# ---------------------------------------------------------------------

class ModbusWriter(ActuatorBase):
    """Modbus RTU single-register write (06H) with pre-allocated buffers."""
    def __init__(self, uart_dev, slave_id=1):
        self.uart = uart_dev
        self.slave_id = slave_id
        self.tx_buf = bytearray(8)
        self.rx_buf = bytearray(8)

    def _crc16(self, data, length):
        crc = 0xFFFF
        for i in range(length):
            crc ^= data[i]
            for _ in range(8):
                if crc & 0x0001:
                    crc = (crc >> 1) ^ 0xA001
                else:
                    crc >>= 1
        return crc

    def set(self, reg_addr, value):
        """Write a 16-bit value to a single holding register."""
        self.tx_buf[0] = self.slave_id
        self.tx_buf[1] = 0x06
        self.tx_buf[2] = (reg_addr >> 8) & 0xFF
        self.tx_buf[3] = reg_addr & 0xFF
        self.tx_buf[4] = (value >> 8) & 0xFF
        self.tx_buf[5] = value & 0xFF
        crc = self._crc16(self.tx_buf, 6)
        self.tx_buf[6] = crc & 0xFF
        self.tx_buf[7] = (crc >> 8) & 0xFF
        try:
            self.uart.write(self.tx_buf)
            time.sleep_ms(100)
            if self.uart.any():
                self.uart.readinto(self.rx_buf)
                return True
        except Exception:
            pass
        return False

    def on(self):
        self.set(0x0000, 0x0001)

    def off(self):
        self.set(0x0000, 0x0000)


# class ModbusMultiWriter(ActuatorBase):
#     """Modbus RTU multi-register write (10H)."""
#     def __init__(self, uart_dev, slave_id=1):
#         self.uart = uart_dev
#         self.slave_id = slave_id
#         self.rx_buf = bytearray(8)
#     def _crc16(self, data, length):
#         crc = 0xFFFF
#         for i in range(length):
#             crc ^= data[i]
#             for _ in range(8):
#                 if crc & 0x0001: crc = (crc >> 1) ^ 0xA001
#                 else: crc >>= 1
#         return crc
#     def set(self, start_reg, values):
#         count = len(values)
#         frame = bytearray(9 + count * 2)
#         frame[0] = self.slave_id
#         frame[1] = 0x10
#         frame[2] = (start_reg >> 8) & 0xFF
#         frame[3] = start_reg & 0xFF
#         frame[4] = (count >> 8) & 0xFF
#         frame[5] = count & 0xFF
#         frame[6] = count * 2
#         for i, v in enumerate(values):
#             frame[7 + i*2] = (v >> 8) & 0xFF
#             frame[8 + i*2] = v & 0xFF
#         crc = self._crc16(frame, 7 + count * 2)
#         frame[-2] = crc & 0xFF
#         frame[-1] = (crc >> 8) & 0xFF
#         try:
#             self.uart.write(frame)
#             time.sleep_ms(100)
#             if self.uart.any(): self.uart.readinto(self.rx_buf)
#             return True
#         except Exception:
#             return False
#     def on(self): pass
#     def off(self): pass


class LocalDisplay(ActuatorBase):
    """SSD1306 I2C OLED display stub."""
    def __init__(self, i2c_bus, width=128, height=64, addr=0x3C):
        self.i2c = i2c_bus
        self.addr = addr
        self.width = width
        self.height = height

    def on(self):
        pass

    def off(self):
        pass

    def set(self, text):
        pass

    def clear(self):
        pass

    def show_text(self, text, x=0, y=0):
        pass
