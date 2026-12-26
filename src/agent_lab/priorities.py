"""Priorities guide research only, never assembly or purchase."""
import re

CORE=re.compile(r'^(ESP(?:32|8266)|STM32|GD32|CH32|RP2\d{3}|ATMEGA|NRF5|DHT\d|AHT\d|SHT\d|BM[PE]\d|BH17|BME|INA\d|REF\d|ADS\d|CH34|CP21|FT23|LMV?\d|ME62|RT91|MT36|TP40|FM40|TPS\d|LGS\d|TPH\d|HK015|CPS\d|XYC-PT|MPU\d)')
BASIC=re.compile(r'^(HDR[-_]|PZ254|排针|排母|[RC]0[2468]0[235]|[RC]1206)')
FUNCTION=re.compile(r'^(?:AO\d|IRF|LCD|OLED|TYPE|USB|FPC|X32|SW|LED|SS\d|BZT|LL41|1N|KH-TYPE|SYD|TS-|HNB)')

def category(model,refs):
    key=model.upper()
    if BASIC.search(key):return 2,'通用连接件或阻容，先查规格、封装和间距'
    if CORE.search(key):return 0,'主控、传感、通信或模拟与电源芯片，优先查手册'
    if FUNCTION.search(key) or re.search('OLED|TYPE-C|轻触',key):return 1,'核对机械尺寸、方向和接口'
    if any(re.fullmatch(r'U\d+',r) for r in refs):return 0,'未识别的 U 位号，先核实型号和类别'
    return 1,'类别待核，先核对用途、封装和规格'


def basics(lib,tag):
    out=[]
    for r in (getattr(lib,'board_rows',{}) or {}).get(tag,[]):
        if len(r)<7:continue
        refs=r[6].split(',')
        if all(re.fullmatch(r'[RC]\d+',x.strip()) for x in refs):
            out.append([r[6],r[2] or r[0],r[3]])
    return out
