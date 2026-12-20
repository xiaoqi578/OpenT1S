# sensor_lib.py
# Sensor driver library for OpenT1S (I2C, ADC, SPI, UART/Modbus, 1-Wire, GPIO).

import time


class SensorBase:
    """Base interface for sensor drivers."""
    def read(self):
        """Return sensor reading tuple or scalar; return None on failure."""
        raise NotImplementedError


# ---------------------------------------------------------------------
# A. I2C Sensors
# ---------------------------------------------------------------------

class SHT20(SensorBase):
    """SHT20 temperature and humidity sensor (I2C, pre-allocated buffers)."""
    def __init__(self, i2c_bus, addr=0x40):
        self.i2c = i2c_bus
        self.addr = addr
        self.rx_buf = bytearray(3)
        self.tx_buf_t = bytearray([0xF3])
        self.tx_buf_h = bytearray([0xF5])

    def read(self):
        try:
            self.i2c.writeto(self.addr, self.tx_buf_t)
            time.sleep_ms(90)
            self.i2c.readfrom_into(self.addr, self.rx_buf)
            t_raw = (self.rx_buf[0] << 8) | self.rx_buf[1]
            temp = -46.85 + 175.72 * (t_raw / 65536.0)

            self.i2c.writeto(self.addr, self.tx_buf_h)
            time.sleep_ms(35)
            self.i2c.readfrom_into(self.addr, self.rx_buf)
            h_raw = (self.rx_buf[0] << 8) | self.rx_buf[1]
            hum = -6.0 + 125.0 * (h_raw / 65536.0)

            return round(temp, 2), round(hum, 1)
        except Exception:
            return None, None


class BME280(SensorBase):
    """BME280 temperature, humidity, and pressure stub (I2C)."""
    def __init__(self, i2c_bus, addr=0x76):
        self.i2c = i2c_bus
        self.addr = addr
        self.rx_buf = bytearray(8)

    def read(self):
        # Stub: replace with register read and compensation math if needed.
        # Returns (temp_c, rh_pct, pressure_hpa).
        return 25.0, 50.0, 1013.25


class SGP41(SensorBase):
    """SGP41 VOC & NOx gas sensor (I2C 0x59)."""
    def __init__(self, i2c_bus, addr=0x59):
        self.i2c = i2c_bus
        self.addr = addr
        self.rx_buf = bytearray(6)
        # Default measure_raw_signals command (RH=50%, T=25C):
        # 0x2612 + 0x8000 (CRC 0xA2) + 0x6666 (CRC 0x93)
        self.tx_cmd = bytearray([0x26, 0x12, 0x80, 0x00, 0xA2, 0x66, 0x66, 0x93])

    def read(self):
        """Return (voc_raw, nox_raw), or (None, None) if absent or CRC fails."""
        try:
            # Returns immediately on NACK if sensor is not connected
            self.i2c.writeto(self.addr, self.tx_cmd)
            time.sleep_ms(50)
            self.i2c.readfrom_into(self.addr, self.rx_buf)

            if self._crc(self.rx_buf[0:2]) != self.rx_buf[2]:
                return None, None
            if self._crc(self.rx_buf[3:5]) != self.rx_buf[5]:
                return None, None

            voc_raw = (self.rx_buf[0] << 8) | self.rx_buf[1]
            nox_raw = (self.rx_buf[3] << 8) | self.rx_buf[4]
            return voc_raw, nox_raw
        except Exception:
            return None, None

    @staticmethod
    def _crc(data):
        crc = 0xFF
        for b in data:
            crc ^= b
            for _ in range(8):
                if crc & 0x80:
                    crc = ((crc << 1) ^ 0x31) & 0xFF
                else:
                    crc = (crc << 1) & 0xFF
        return crc


class BME680(SensorBase):
    """BME680 / BME690 environmental sensor (I2C 0x76/0x77) with auto-reconnect."""
    def __init__(self, i2c_bus, addr=0x76):
        self.i2c = i2c_bus
        self.addr = addr
        self._drv = None
        self._last_probe = 0

    def _init_device(self):
        try:
            import bme680
            self._drv = bme680.BME680_I2C(self.i2c, address=self.addr)
            return True
        except Exception:
            self._drv = None
            return False

    def read(self):
        """Return (temp_c, rh_pct, pressure_hpa, gas_ohm), or 4x None if disconnected."""
        try:
            if self._drv is None:
                # Throttle re-probe to once every 2 s when disconnected
                now = time.ticks_ms()
                if time.ticks_diff(now, self._last_probe) < 2000:
                    return None, None, None, None
                self._last_probe = now
                if not self._init_device():
                    return None, None, None, None

            t = round(self._drv.temperature, 2)
            h = round(self._drv.humidity, 1)
            p = round(self._drv.pressure, 2)
            gas = round(self._drv.gas, 0)
            return t, h, p, gas
        except Exception:
            # Drop handle on bus fault so next probe re-initializes it
            self._drv = None
            return None, None, None, None


BME690 = BME680


class BH1750(SensorBase):
    """BH1750 ambient light sensor (I2C)."""
    def __init__(self, i2c_bus, addr=0x23):
        self.i2c = i2c_bus
        self.addr = addr
        self.rx_buf = bytearray(2)
        self.tx_cmd = bytearray([0x10])  # Continuous high-resolution mode

    def read(self):
        try:
            self.i2c.writeto(self.addr, self.tx_cmd)
            time.sleep_ms(120)
            self.i2c.readfrom_into(self.addr, self.rx_buf)
            lux = ((self.rx_buf[0] << 8) | self.rx_buf[1]) / 1.2
            return round(lux, 1)
        except Exception:
            return None


class CCS811(SensorBase):
    """CCS811 eCO2 / TVOC sensor stub (I2C)."""
    def __init__(self, i2c_bus, addr=0x5A):
        self.i2c = i2c_bus
        self.addr = addr
        self.rx_buf = bytearray(4)

    def read(self):
        # Stub: read 4 bytes from ALG_RESULT_DATA (0x02) -> (eCO2 ppm, TVOC ppb)
        return 400, 0


# ---------------------------------------------------------------------
# B. Analog (ADC) Sensors
# ---------------------------------------------------------------------

class AnalogPressureSensor(SensorBase):
    """Generic 4-20 mA / 0-5V pressure transmitter scaled to 12-bit ADC."""
    def __init__(self, adc_obj, max_range=40.0):
        self.adc = adc_obj
        self.max_range = max_range

    def read(self):
        try:
            raw_adc = self.adc.read()
            # Zero-deadband clamp for floating/open input (< ~0.28V)
            if raw_adc < 350:
                return 0.0
            val = (raw_adc / 4095.0) * self.max_range
            return round(val, 2)
        except Exception:
            return None


class AnalogCurrentSensor(SensorBase):
    """Linear 4-20 mA transmitter scaling example (12-bit ADC)."""
    def __init__(self, adc_hw, min_range=0.0, max_range=100.0):
        self.adc = adc_hw
        self.min_range = min_range
        self.max_range = max_range

    def read(self):
        try:
            raw_adc = self.adc.read()
            val = self.min_range + (raw_adc / 4095.0) * (self.max_range - self.min_range)
            return round(val, 2)
        except Exception:
            return None


# ---------------------------------------------------------------------
# C. SPI Sensors
# ---------------------------------------------------------------------

class MAX31865(SensorBase):
    """MAX31865 PT100 RTD interface stub (SPI)."""
    def __init__(self, spi_bus, cs_pin):
        self.spi = spi_bus
        self.cs = cs_pin
        self.rx_buf = bytearray(2)

    def read(self):
        # Stub: read RTD registers and apply Callendar-Van Dusen equation
        return 100.5


# ---------------------------------------------------------------------
# D. UART / RS-485 Sensors
# ---------------------------------------------------------------------

class ModbusMeter(SensorBase):
    """Modbus RTU holding-register reader (03H) over UART/RS-485."""
    def __init__(self, uart_dev, slave_id=1):
        self.uart = uart_dev
        self.slave_id = slave_id
        self.rx_buf = bytearray(32)
        # Pre-built 03H request frame (append CRC16 for target meter)
        self.tx_cmd = bytearray([slave_id, 0x03, 0x00, 0x00, 0x00, 0x02, 0x00, 0x00])

    def read_power(self):
        try:
            self.uart.write(self.tx_cmd)
            time.sleep_ms(100)
            if self.uart.any():
                self.uart.readinto(self.rx_buf)
                # Unpack response registers according to meter register map
                return 2.5
        except Exception:
            pass
        return None


# ---------------------------------------------------------------------
# E. 1-Wire & Digital GPIO Sensors
# ---------------------------------------------------------------------

class DS18B20(SensorBase):
    """DS18B20 1-Wire temperature sensor."""
    def __init__(self, pin_obj):
        try:
            import onewire, ds18x20
            self.ow = onewire.OneWire(pin_obj)
            self.ds = ds18x20.DS18X20(self.ow)
            self.roms = self.ds.scan()
        except Exception:
            self.ds = None
            self.roms = []

    def read(self):
        try:
            if not self.ds or not self.roms:
                return None
            self.ds.convert_temp()
            # Blocking 750 ms conversion; use non-blocking state machine for >1 Hz loops
            time.sleep_ms(750)
            return round(self.ds.read_temp(self.roms[0]), 2)
        except Exception:
            return None


class PIRSensor(SensorBase):
    """Digital PIR motion input (GPIO IN)."""
    def __init__(self, pin_obj):
        self.pin = pin_obj

    def read(self):
        try:
            return self.pin.value() == 1
        except Exception:
            return False
