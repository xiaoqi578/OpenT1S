import time

class SensorBase:
    """传感器基类契约"""
    def read(self):
        """返回 (val1, val2, ...)，若无则返回 None"""
        raise NotImplementedError

# =====================================================================
# A. I2C 总线类
# =====================================================================
class SHT20(SensorBase):
    """SHT20 温湿度传感器 (I2C) - 零内存分配优化"""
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
    """BME280 温湿度气压传感器 (I2C) 驱动原型"""
    def __init__(self, i2c_bus, addr=0x76):
        self.i2c = i2c_bus
        self.addr = addr
        self.rx_buf = bytearray(8)
    def read(self):
        # 内部寄存器读取和补偿计算省略，仅作原型示范
        # 返回 (温度°C, 湿度%, 气压hPa)
        return 25.0, 50.0, 1013.25

class SGP41(SensorBase):
    """SGP41 VOC & NOx 室内空气质量双气体传感器 (I2C 0x59) - 工业级即插即用"""
    def __init__(self, i2c_bus, addr=0x59):
        self.i2c = i2c_bus
        self.addr = addr
        self.rx_buf = bytearray(6)
        # 默认无补偿测量指令: measure_raw_signals(RH=50%, T=25°C)
        # 0x2612 + 0x8000(CRC 0xA2) + 0x6666(CRC 0x93)
        self.tx_cmd = bytearray([0x26, 0x12, 0x80, 0x00, 0xA2, 0x66, 0x66, 0x93])

    def read(self):
        """读取 (VOC原始值, NOx原始值)，若未接入则 0.1ms 快速逃逸返回 (None, None)"""
        try:
            # 1. 尝试发送采样指令（若未插传感器，第 9 时钟周期 NACK 立即抛出 OSError 退出，耗时 < 0.1ms）
            self.i2c.writeto(self.addr, self.tx_cmd)

            # 2. SGP41 物理加热采样耗时 50ms
            time.sleep_ms(50)

            # 3. 读回 6 字节数据 (VOC 2B + CRC 1B + NOx 2B + CRC 1B)
            self.i2c.readfrom_into(self.addr, self.rx_buf)

            # 4. CRC8 完整性校验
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
    """BME680 / BME690 四合一环境传感器 (I2C 0x76/0x77) - 工业级即插即用自愈架构"""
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
        """读取 (温度°C, 湿度%, 气压hPa, 气体阻抗Ω)，未接或拔出返回 (None, None, None, None)"""
        try:
            if self._drv is None:
                # 节流探测：未插设备时每 2 秒仅探测一次，杜绝频繁总线报错
                now = time.ticks_ms()
                if time.ticks_diff(now, self._last_probe) < 2000:
                    return None, None, None, None
                self._last_probe = now
                if not self._init_device():
                    return None, None, None, None

            # 读取四合一环境参数
            t = round(self._drv.temperature, 2)
            h = round(self._drv.humidity, 1)
            p = round(self._drv.pressure, 2)
            gas = round(self._drv.gas, 0)
            return t, h, p, gas
        except Exception:
            # 现场热拔出保护：注销驱动句柄，等待重新插入自愈
            self._drv = None
            return None, None, None, None

BME690 = BME680  # 工业别名兼容

class BH1750(SensorBase):
    """BH1750 光照度传感器 (I2C) - 零分配优化"""
    def __init__(self, i2c_bus, addr=0x23):
        self.i2c = i2c_bus
        self.addr = addr
        self.rx_buf = bytearray(2)
        self.tx_cmd = bytearray([0x10]) # 连续高分辨率模式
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
    """CCS811 eCO2/TVOC 空气质量传感器 (I2C)"""
    def __init__(self, i2c_bus, addr=0x5A):
        self.i2c = i2c_bus
        self.addr = addr
        self.rx_buf = bytearray(4)
    def read(self):
        # 读取 0x02 寄存器 (ALG_RESULT_DATA) 4 bytes
        # 仅作原型示范，返回 (eCO2 ppm, TVOC ppb)
        return 400, 0

# =====================================================================
# B. ADC 模拟量类
# =====================================================================
class AnalogPressureSensor(SensorBase):
    """通用工业 4-20mA / 0-5V 转电压变送器 (ADC)"""
    def __init__(self, adc_obj, max_range=40.0):
        self.adc = adc_obj
        self.max_range = max_range # 例如量程 40.0 kPa
        
    def read(self):
        try:
            raw_adc = self.adc.read()
            # 工业零点死区截断：ESP32 悬空感应电平通常在 raw_adc 100~350 之间
            # 低于 350 (约 0.28V) 判定为零点底噪/断线，强行归零
            if raw_adc < 350:
                return 0.0
            # 假设硬件通过电阻网络映射为了 0~3.3V，ADC 为 12bit (0-4095)
            val = (raw_adc / 4095.0) * self.max_range
            return round(val, 2)
        except Exception:
            return None

class AnalogCurrentSensor(SensorBase):
    """工业 4-20mA 变送器 (ADC) 驱动原型
    假设外围电路(如 165 欧电阻)已将 4-20mA 映射至对应电压范围。
    本原型仅作占位参考，演示量程映射"""
    def __init__(self, adc_hw, min_range=0.0, max_range=100.0):
        self.adc = adc_hw
        self.min_range = min_range
        self.max_range = max_range
    def read(self):
        try:
            raw_adc = self.adc.read()
            # 简化的线性映射算法 (工业级需考虑零漂补偿和卡尔曼滤波)
            val = self.min_range + (raw_adc / 4095.0) * (self.max_range - self.min_range)
            return round(val, 2)
        except Exception:
            return None

# =====================================================================
# C. SPI 总线类
# =====================================================================
class MAX31865(SensorBase):
    """MAX31865 PT100 高精度测温 (SPI) 驱动原型"""
    def __init__(self, spi_bus, cs_pin):
        self.spi = spi_bus
        self.cs = cs_pin
        self.rx_buf = bytearray(2)
    def read(self):
        # SPI 读取寄存器并使用 Callendar-Van Dusen 公式计算电阻/温度
        # 仅作原型示范，返回 温度°C
        return 100.5 

# =====================================================================
# D. UART / RS485 类
# =====================================================================
class ModbusMeter(SensorBase):
    """通用 Modbus RTU 电表/传感器 (UART) - 零分配优化"""
    def __init__(self, uart_dev, slave_id=1):
        self.uart = uart_dev
        self.slave_id = slave_id
        self.rx_buf = bytearray(32)
        # 预构 Modbus 读保持寄存器命令 (03H)
        self.tx_cmd = bytearray([slave_id, 0x03, 0x00, 0x00, 0x00, 0x02, 0x00, 0x00]) 
        
    def read_power(self):
        try:
            self.uart.write(self.tx_cmd)
            time.sleep_ms(100)
            if self.uart.any():
                self.uart.readinto(self.rx_buf)
                # 需根据协议解包，此处理想返回解析好的 float
                return 2.5 # kW
        except Exception:
            pass
        return None

# =====================================================================
# E. 1-Wire / 纯数字 GPIO
# =====================================================================
class DS18B20(SensorBase):
    """DS18B20 单总线温度传感器 (需挂载 onewire 驱动)"""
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
            # 注意: 此处为简化，实际不可在 10Hz 下阻塞 750ms，需改为状态机或协程
            time.sleep_ms(750) 
            return round(self.ds.read_temp(self.roms[0]), 2)
        except Exception:
            return None

class PIRSensor(SensorBase):
    """HC-SR501 人体红外热释电 (纯 GPIO IN)"""
    def __init__(self, pin_obj):
        self.pin = pin_obj
    def read(self):
        try:
            return self.pin.value() == 1
        except Exception:
            return False
