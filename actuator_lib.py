import time

class ActuatorBase:
    """执行器抽象基类契约"""
    def on(self):
        """启动/接通"""
        raise NotImplementedError
    def off(self):
        """停止/断开"""
        raise NotImplementedError
    def set(self, value):
        """设置输出值 (占空比/角度/寄存器值)"""
        raise NotImplementedError

# =====================================================================
# A. 开关与离散量控制 (纯 GPIO 输出)
# =====================================================================
class Relay(ActuatorBase):
    """电磁继电器 / 交流接触器 (GPIO) - 低电平触发"""
    def __init__(self, pin_obj, active_low=True):
        self.pin = pin_obj
        self.active_low = active_low
        # 上电安全：强制断开
        self.off()

    def on(self):
        """吸合继电器 (接通负载)"""
        self.pin.value(0 if self.active_low else 1)

    def off(self):
        """释放继电器 (切断负载)"""
        self.pin.value(1 if self.active_low else 0)

    def set(self, state):
        """布尔控制: True=吸合, False=释放"""
        self.on() if state else self.off()

    def toggle(self):
        """翻转当前状态"""
        current = self.pin.value()
        self.pin.value(1 - current)

    def is_on(self):
        """查询当前是否处于吸合状态"""
        v = self.pin.value()
        return (v == 0) if self.active_low else (v == 1)

class SolenoidValve(ActuatorBase):
    """电磁阀 (气动/液压/水路灌溉) - GPIO 控制"""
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
#     """固态继电器 (高频无声通断, 适用于加热管/烤箱) - GPIO 控制"""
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
    """三色声光报警塔 (红/黄/绿 + 蜂鸣器) - 多路 GPIO"""
    def __init__(self, pin_red=None, pin_yellow=None, pin_green=None, pin_buzzer=None, active_low=True):
        self.pins = {
            'red': pin_red,
            'yellow': pin_yellow,
            'green': pin_green,
            'buzzer': pin_buzzer,
        }
        self.active_low = active_low
        # 上电安全：全部熄灭
        self.off()

    def _set_pin(self, pin, state):
        if pin:
            if self.active_low:
                pin.value(0 if state else 1)
            else:
                pin.value(1 if state else 0)

    def on(self):
        """全亮 + 蜂鸣 (紧急报警)"""
        for p in self.pins.values():
            self._set_pin(p, True)

    def off(self):
        """全灭 + 静音"""
        for p in self.pins.values():
            self._set_pin(p, False)

    def set(self, color, state=True):
        """控制单路: set('red', True) / set('buzzer', False)"""
        pin = self.pins.get(color)
        self._set_pin(pin, state)

    def alarm(self):
        """标准报警模式: 红灯亮 + 蜂鸣器响, 其余灭"""
        self.off()
        self._set_pin(self.pins.get('red'), True)
        self._set_pin(self.pins.get('buzzer'), True)

    def normal(self):
        """正常运行模式: 仅绿灯亮"""
        self.off()
        self._set_pin(self.pins.get('green'), True)

    def warning(self):
        """警告模式: 仅黄灯亮"""
        self.off()
        self._set_pin(self.pins.get('yellow'), True)

# =====================================================================
# B. 模拟量与比例控制 (PWM / DAC)
# =====================================================================
class PWMFan(ActuatorBase):
    """PWM 调速风扇 / 水泵 - 占空比控制"""
    def __init__(self, pwm_obj, min_duty=0, max_duty=1023):
        self.pwm = pwm_obj
        self.min_duty = min_duty
        self.max_duty = max_duty
        # 上电安全：停转
        self.off()

    def on(self):
        """全速运转"""
        self.pwm.duty(self.max_duty)

    def off(self):
        """完全停转"""
        self.pwm.duty(0)

    def set(self, percent):
        """按百分比设置转速: 0~100"""
        percent = max(0, min(100, percent))
        duty = int(self.min_duty + (self.max_duty - self.min_duty) * percent / 100)
        self.pwm.duty(duty)

    def get_percent(self):
        """查询当前转速百分比"""
        d = self.pwm.duty()
        if self.max_duty == self.min_duty:
            return 0
        return int((d - self.min_duty) / (self.max_duty - self.min_duty) * 100)

# class PWMHeater(ActuatorBase):
#     """PWM 加热控制 (恒温箱/烤炉/热床) - 占空比即功率"""
#     def __init__(self, pwm_obj, max_duty=1023):
#         self.pwm = pwm_obj
#         self.max_duty = max_duty
#         self.off()
#     def on(self):
#         self.pwm.duty(self.max_duty)
#     def off(self):
#         self.pwm.duty(0)
#     def set(self, percent):
#         """按百分比设置加热功率: 0~100"""
#         percent = max(0, min(100, percent))
#         self.pwm.duty(int(self.max_duty * percent / 100))

# class AnalogOutput(ActuatorBase):
#     """0-10V / 4-20mA 模拟量输出 (通过外部 DAC 或 PWM+RC 滤波)
#        典型应用: 控制变频器转速
#     """
#     def __init__(self, pwm_obj, max_duty=1023):
#         self.pwm = pwm_obj
#         self.max_duty = max_duty
#         self.off()
#     def on(self):
#         self.pwm.duty(self.max_duty)
#     def off(self):
#         self.pwm.duty(0)
#     def set(self, percent):
#         """按百分比设置输出电压/电流: 0~100 → 0V~10V / 4mA~20mA"""
#         percent = max(0, min(100, percent))
#         self.pwm.duty(int(self.max_duty * percent / 100))

# =====================================================================
# C. 运动控制 (脉冲时序)
# =====================================================================

class StepperController(ActuatorBase):
    """步进电机 (RMT 高速脉冲驱动) - 工业级精准运动控制原型
       使用 ESP32 硬件 RMT 避免 CPU 阻塞，实现超高速无抖动运行
    """
    def __init__(self, rmt_obj, pin_dir):
        self.rmt = rmt_obj
        self.dir = pin_dir
        self.off()
    def on(self):
        pass # RMT 发送即自动运行
    def off(self):
        pass # RMT 停止
    def move(self, steps, direction=1):
        """走指定步数: steps=步数, direction=1正转/0反转"""
        self.dir.value(direction)
        # 此处原型：利用 RMT 发生器写一串精准的 50% 占空比脉冲
        pulse = (100, 100) # (高电平tick, 低电平tick)
        try:
            self.rmt.write_pulses([pulse] * abs(steps), start=1)
        except Exception:
            pass

# class ServoMotor(ActuatorBase):
#     """标准舵机 (PWM 角度控制, 50Hz, 0.5ms~2.5ms 脉宽)"""
#     def __init__(self, pwm_obj):
#         self.pwm = pwm_obj
#         self.pwm.freq(50) # 舵机标准频率
#         self.off()
#     def on(self):
#         self.set(90) # 居中
#     def off(self):
#         self.pwm.duty(0)
#     def set(self, angle):
#         """设置舵机角度: 0~180 度"""
#         angle = max(0, min(180, angle))
#         # 0° → duty≈26, 180° → duty≈128 (基于 10bit, 50Hz)
#         duty = int(26 + (128 - 26) * angle / 180)
#         self.pwm.duty(duty)

# =====================================================================
# D. 总线级控制 (UART / RS485 / I2C)
# =====================================================================
class ModbusWriter(ActuatorBase):
    """Modbus RTU 写单寄存器 (06H 功能码) - 零分配优化"""
    def __init__(self, uart_dev, slave_id=1):
        self.uart = uart_dev
        self.slave_id = slave_id
        self.tx_buf = bytearray(8)   # 06H 请求帧固定 8 字节
        self.rx_buf = bytearray(8)   # 06H 回复帧固定 8 字节

    def _crc16(self, data, length):
        """Modbus CRC16 校验计算"""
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
        """写单个保持寄存器: reg_addr=寄存器地址, value=16位数值"""
        self.tx_buf[0] = self.slave_id
        self.tx_buf[1] = 0x06   # 功能码: 写单寄存器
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
        """示例: 写 0x0001 到寄存器 0x0000 (启动)"""
        self.set(0x0000, 0x0001)

    def off(self):
        """示例: 写 0x0000 到寄存器 0x0000 (停止)"""
        self.set(0x0000, 0x0000)

# class ModbusMultiWriter(ActuatorBase):
#     """Modbus RTU 写多寄存器 (10H 功能码)
#        用于一次性下发多个参数 (如变频器的频率+加速时间+减速时间)
#     """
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
#         """写多寄存器: start_reg=起始地址, values=16位数值列表"""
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
    """SSD1306 OLED 显示屏 (I2C) - 本地 HMI 信息输出"""
    def __init__(self, i2c_bus, width=128, height=64, addr=0x3C):
        self.i2c = i2c_bus
        self.addr = addr
        self.width = width
        self.height = height
        # 初始化序列省略 (需发送完整的 SSD1306 命令流)
    def on(self):
        """点亮屏幕"""
        pass  # 发送 0xAF 命令
    def off(self):
        """熄灭屏幕"""
        pass  # 发送 0xAE 命令
    def set(self, text):
        """在屏幕上显示一行文本 (需自行实现字体渲染)"""
        pass
    def clear(self):
        pass
    def show_text(self, text, x=0, y=0):
        pass
