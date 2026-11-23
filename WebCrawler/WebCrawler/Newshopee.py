# -*- coding: utf-8 -*-
"""
Created on Sat Mar 27 12:23:27 2021

@author: dermo
"""
import Service.SQLConnect as SQLConnect
import io
import os
import psutil
import time
import datetime
import pytesseract
from PIL import Image
import paddle
import ddddocr
import re
import subprocess
from PIL import Image, ImageEnhance, ImageFilter
from ppadb.client import Client as AdbClient
#from datetime import datetime
import gc
import sys
from paddleocr import PaddleOCR #paddlepaddle
import subprocess
import re
import cv2
import Service.SettingReader as SettingReader
import threading
import socket
import struct
from pathlib import Path
import requests
import uiautomator2 as u2
import random
import json

LAST_SEND_FILE = Path("last_line_send.txt")

CHANNEL_ACCESS_TOKEN = ""
TO_USER_ID = ""

TotalCount = 0
device_id = ''
deviceid = ''
ocr = ddddocr.DdddOcr()
Pocr = PaddleOCR(use_angle_cls=False, lang='ch')  # lang='ch' 支援
Leftspace = 0
jump = 0
BaseJump = 0
resolution_width = 0
resolution_height = 0
dpi = 10
ErrorCount = 0
nextsession = 0
last_date = datetime.date.today()
okflag = 0
nextflag = 0

# 基準解析度（你定點位用的那台）
BASE_WIDTH  = 1080
BASE_HEIGHT = 2400
BASE_DPI = 420

def check_garbage_objects():
    gc.collect()  # 手動觸發垃圾回收
    uncollected = gc.garbage
    print(f"[GC] 未回收對象數量：{len(uncollected)}")
    
def print_memory_usage():
    process = psutil.Process(os.getpid())
    mem = process.memory_info().rss / 1024 / 1024  # 單位 MB
    print(f"[記憶體使用量]：{mem:.2f} MB")
    
def connect(serial: str):
    client = AdbClient(host='127.0.0.1', port=5037)

    try:
        devices = client.devices()
    except Exception as e:
        if e.args[0].find("Is adb running on your computer?") > -1 :
            subprocess.run(["adb", "start-server"])
            devices = client.devices()
    if not devices:
        print('No devices')
        sys.exit()

    # 嘗試找出符合 serial 的裝置
    for device in devices:
        print(str(device.serial))
        if device.serial == serial:
            print(f'Connected to {device}')
            return device, client

    # 找不到時回傳第一筆裝置
    if serial == "":
        fallback_device = devices[0]
        print(f'Device with serial "{serial}" not found, fallback to {fallback_device.serial}')
        #quit()
    else:
        sys.exit()
    return fallback_device, client

def tap(device, position):
    device.shell(f'input tap {position}')
    

def select_from_dropdown(device, dropdown_position, text,option_position):
    # 點擊下拉清單以打開
    tap(device, dropdown_position)
    time.sleep(1.0)  # 等待輸入框激活
    
    # 輸入文字
    input_characters(device, text)
    time.sleep(1.0)  # 等待輸入框激活
    # 選擇清單中的選項
    tap(device, option_position)
    
def input_text_in_field(device, field_position, text):
    # 點擊輸入框位置以激活
    tap(device, field_position)
    time.sleep(0.5)  # 等待輸入框激活
    # 輸入文字
    input_characters(device, text_to_input)
    
    
def input_characters(device, characters):
    keycode_map = {
        '0': 7, '1': 8, '2': 9, '3': 10, '4': 11, '5': 12,
        '6': 13, '7': 14, '8': 15, '9': 16,
        'a': 29, 'b': 30, 'c': 31, 'd': 32, 'e': 33, 'f': 34,
        'g': 35, 'h': 36, 'i': 37, 'j': 38, 'k': 39, 'l': 40,
        'm': 41, 'n': 42, 'o': 43, 'p': 44, 'q': 45, 'r': 46,
        's': 47, 't': 48, 'u': 49, 'v': 50, 'w': 51, 'x': 52,
        'y': 53, 'z': 54,
        'A': 29, 'B': 30, 'C': 31, 'D': 32, 'E': 33, 'F': 34,
        'G': 35, 'H': 36, 'I': 37, 'J': 38, 'K': 39, 'L': 40,
        'M': 41, 'N': 42, 'O': 43, 'P': 44, 'Q': 45, 'R': 46,
        'S': 47, 'T': 48, 'U': 49, 'V': 50, 'W': 51, 'X': 52,
        'Y': 53, 'Z': 54,
        ' ': 62,  # 空格
        '\t': 61,  # Tab (用于跳到下一个输入框)
    }
    
    for char in characters:
        if char in keycode_map:
            input_keyevent(device, keycode_map[char])
        else:
            print(f"Character '{char}' is not supported.")
     
def input_keyevent(device, keycode):
    device.shell(f'input keyevent {keycode}')
    
def click_action(d, x, y, action="click", duration=0.1):
    """
    action: "click" (點擊), "long_click" (長按)
    duration: 按壓時間
    """
    if action == "long_click":
        print(f"⏳ 長按座標: ({x}, {y})")
        d.long_click(x, y, duration)
    else:
        print(f"🎯 點擊座標: ({x}, {y})")
        d.click(x, y)


def swipe_to_position(device, start, end, duration=500):
    device.shell(f'input swipe {start} {end} {duration}')
    time.sleep(1)  # 等待滑动完成

# def capture_screenshot(device=None, local_filename='full_screen.png'):
#     remote_path = "/sdcard/screen.png"

#     try:
#         # 使用 adb shell screencap 指令截圖
        #os.system(f"adb shell screencap -p {remote_path}")
#         time.sleep(0.5)  # 確保檔案生成完成

#         # 將圖片從設備拉回本地
#         os.system(f"adb pull {remote_path} {local_filename}")

#         # 刪除設備端檔案（可選）
#         os.system(f"adb shell rm {remote_path}")

#         # 開啟並回傳圖片物件
#         img = Image.open(local_filename)
        
#         img.save(os.path.join(os.getcwd(), 'full_screen.png'))
        
#         return img

#     except Exception as e:
#         print(f"截圖失敗：{e}")
#         return None
    
def adb_init(device_id):

  
    # 1. 重新啟動 ADB（避免長時間卡死）
    subprocess.run(["adb", "kill-server"])
    time.sleep(2.0)
    subprocess.run(["adb", "start-server"])
    time.sleep(2.0)
    # 2. 重新連線裝置
    subprocess.run(["adb", "-s", device_id, "wait-for-device"])

    # 3. 讓手機永遠不睡眠
    subprocess.run([
        "adb", "-s", device_id, 
        "shell", "settings", "put", "global", "stay_on_while_plugged_in", "3"
    ])

    # 4. 關閉 Doze（避免 framebuffer / GPU 停止渲染）
    subprocess.run([
        "adb", "-s", device_id,
        "shell", "dumpsys", "deviceidle", "disable"
    ])

    # 5. 防止 USB 進入省電模式
    subprocess.run([
        "adb", "-s", device_id,
        "shell", "svc", "usb", "setFunctions", "mtp"
    ])

    # 6. 再執行 root（若裝置支援）
    try:
        subprocess.run(["adb", "-s", device_id, "root"], check=True)
    except:
        print("裝置不支援 adb root，忽略")

    print(f"{device_id} 初始化完成，可開始穩定截圖。")

    subprocess.run(["adb", "-s", device_id, "shell", "killall", "surfaceflinger"])
    time.sleep(2)

    #subprocess.run(["adb", "-s", device_id, "shell", "input", "keyevent", "26"])  # 電源鍵
    #time.sleep(1)
    #subprocess.run(["adb", "-s", device_id, "shell", "input", "keyevent", "3"])   # Home
    subprocess.run([
        "adb", "-s", device_id, 
        "shell", "wm", "size", f"{resolution_width}x{resolution_height}"
    ])
    time.sleep(1)
    subprocess.run(["adb", "-s", device_id, "shell", "wm", "size", "reset"])

    subprocess.run(["adb", "-s", device_id, "root"], check=True)

def capture_screenshot(device):
    try:
        result = device.screencap()
        img = Image.open(io.BytesIO(result))
         # 保存到当前工作目录
        img.save(os.path.join(os.getcwd(), 'full_screen_'+str(deviceid)+'.png'))

     
    except:
        img = None 
    return img

def is_black_image(threshold=10):
    import numpy as np
    """
    threshold = 平均亮度低於多少視為黑畫面（0~255）
    """
    image = Image.open(os.path.join(os.getcwd(), 'cropped_image_'+str(deviceid)+'.png')).convert("L")  # 轉灰階
    arr = np.array(image)
    mean_brightness = arr.mean()
    return mean_brightness < threshold
def crop_image(img, start_point, end_point):
    try:
        image2 = Image.open(os.path.join(os.getcwd(), 'full_screen_'+str(deviceid)+'.png')).convert("RGB")
         
        left, top = start_point
        right, bottom = end_point
        cropped_img = image2.crop((left, top, right, bottom))
         # 保存到当前工作目录
        cropped_img.save(os.path.join(os.getcwd(), 'cropped_image_'+str(deviceid)+'.png'))

        # 判斷是否黑畫面
        if is_black_image():
            print("⚠️  偵測到黑畫面！開始修復...")
            adb_recover(device_id)
            # 修好後重新建立 device 連線
            d = adbutils.adb.device(device_id)

    except Exception as e:
        cropped_img = None
    return cropped_img

def ddddocr_image(img):
    image = Image.open(os.path.join(os.getcwd(), 'cropped_image_'+str(deviceid)+'.png')).convert("RGB")
    result = ocr.classification(image, png_fix=True)

    return result



def pytesseract_image(img):
    image = Image.open(os.path.join(os.getcwd(), 'cropped_image_'+str(deviceid)+'.png')).convert("RGB")
    if img == None:
        return ""
    result = pytesseract.image_to_string(img)
    return result

def pytesseract_image_Chitra(img):
    image = Image.open(os.path.join(os.getcwd(), 'cropped_image_'+str(deviceid)+'.png')).convert("RGB")
    
    # 轉灰階
    gray_image = image.convert('L')
    # 增強對比度
    enhancer = ImageEnhance.Contrast(gray_image)
    enhanced_image = enhancer.enhance(2.0)
    # 去噪
    filtered_image = enhanced_image.filter(ImageFilter.MedianFilter())
    
    result = pytesseract.image_to_string(filtered_image, lang='chi_tra')
    return result

def paddleocr_image(img_path):
    full_path = os.path.join(os.getcwd(),  'cropped_image_'+str(deviceid)+'.png')
    results = Pocr.ocr(full_path)
    # 組合所有辨識到的文字
    text = '\n'.join([ line[1][0] for block in results for line in block ])
    return text

def check_error_code(text, error_code):
    # 检查文本中是否包含指定的错误码
    if error_code in text:
        return True
    return False

def turn_off_screen():
    try:
        #subprocess.run(["adb", "-s", device_id, "root"], check=True)
        
        # if deviceid == "R58N10RXWVF":
        #     print("R58N10RXWVF 不動作")
        #     # 禁用自動亮度調整
        #     #subprocess.run(["adb", "-s", device_id, "shell", "settings", "put", "system", "screen_brightness_mode", "0"], check=True)
    
        #     # 將亮度設置為最低，接近關閉背光
        #     #subprocess.run(["adb", "-s", device_id, "shell", "settings", "put", "system", "screen_brightness", "50"], check=True)
        # else:
        #     # 禁用自動亮度調整
        #     subprocess.run(["adb", "-s", device_id, "shell", "settings", "put", "system", "screen_brightness_mode", "0"], check=True)
    
        #     # 將亮度設置為最低，接近關閉背光
        #     subprocess.run(["adb", "-s", device_id, "shell", "settings", "put", "system", "screen_brightness", "5"], check=True)
  

        print("螢幕已關閉")
    except Exception as e:
        print(f"錯誤")
   
def turn_on_screen():
    try:
        #subprocess.run(["adb", "-s", device_id, "root"], check=True)
        
        # if deviceid == "R58N10RXWVF":
        #     print("R58N10RXWVF 不動作")
        #     # 禁用自動亮度調整
        #     #subprocess.run(["adb", "-s", device_id, "shell", "settings", "put", "system", "screen_brightness_mode", "0"], check=True)
    
        #     # 將亮度設置為最低，接近關閉背光
        #     #subprocess.run(["adb", "-s", device_id, "shell", "settings", "put", "system", "screen_brightness", "50"], check=True)
        # else:
        #     # 禁用自動亮度調整
        #     subprocess.run(["adb", "-s", device_id, "shell", "settings", "put", "system", "screen_brightness_mode", "0"], check=True)
    
        #     # 將亮度設置為最低，接近關閉背光
        #     subprocess.run(["adb", "-s", device_id, "shell", "settings", "put", "system", "screen_brightness", "5"], check=True)
  
        print("螢幕已開啟")
    except Exception as e:
        print(f"錯誤")
def Key_Return():
    global d
    try:
        #subprocess.run(["adb", "-s", device_id, "shell", "input", "keyevent", "4"], check=True)
        d.press("back")
        print("Key_Return")
    except Exception as e:
        print(f"Key_Return 錯誤")

# 定義不需清理的白名單（填入 App Package Name）
# 特別注意：uiautomator 相關服務若被強制關閉，自動化腳本可能會中斷
WHITELIST = {
    "com.github.uiautomator",
    "com.github.uiautomator.test",
    "com.shopee.tw",          # 範例：不想關閉的 App
    "com.gombosdev.ampere",   # 範例：電量監控工具
    "fastcharger.smartcharging.batterysaver.batterydoctor",

}

def clear_phone_memory():
    print("正在連線手機並獲取 App 列表...")
    try:
        # 1. 獲取所有第三方應用的包名
        result = subprocess.run(
            ['adb', "-s", device_id, 'shell', 'pm', 'list', 'packages', '-3'], 
            capture_output=True, text=True, check=True
        )
        
        packages = result.stdout.strip().split('\n')
        
        # 2. 逐一比對並強制停止
        for pkg in packages:
            if not pkg:
                continue
                
            pkg_name = pkg.replace("package:", "").strip()
            
            # 檢查是否在白名單中
            if pkg_name in WHITELIST:
                print(f"⏩ 跳過白名單: {pkg_name}")
                continue

            print(f"正在關閉: {pkg_name}")
            subprocess.run(['adb', "-s", device_id, 'shell', 'am', 'force-stop', pkg_name])
                
        print("✨ 背景記憶體清理完成！")
        
    except subprocess.CalledProcessError:
        print("❌ 失敗：請檢查手機是否連線、ADB 是否設定正確、或是否開啟 USB 偵錯。")
 
def log(message):
    # 取得當前時間，並格式化為 年-月-日 時:分:秒
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 將時間與原本的訊息結合
    log_entry = f"[{current_time}] {message}\n"
    
    with open("log.txt", "a", encoding="utf-8") as f:
        f.write(log_entry)
       
def validate_block(elements):
    # 在迴圈外準備好變數
    target_float = None
    target_time = None
    found_keyword = False  # 狀態開關：是否已經看到「直播間蝦幣」

    for el in elements:
        text = el.text
        # print("text:" + str(text))  # 如果除錯需要，可以把這行註解打開
        
        # 確保 text 不是 None 且不是全空白
        if text is None:
            continue
        clean_text = str(text).strip()
        if not clean_text:
            continue

        # 1. 【先找到 直播間蝦幣】
        if not found_keyword:
            if "直播間蝦幣" in clean_text:
                found_keyword = True  # 看到關鍵字了，打開開關！
            continue # 換下一個元素繼續

        # 2. 【再找到 數值 和 分鐘:秒數】 (只有開關打開時才會執行這裡)
        if found_keyword:
            # 嘗試抓取 0~5 的數值 (如果還沒抓過的話)
            if target_float is None and re.fullmatch(r'0*(?:[0-4](?:\.\d+)?|5(?:\.0*)?)', clean_text):
                target_float = float(clean_text)
                
            # 嘗試抓取 分鐘:秒數 (如果還沒抓過的話)
            elif target_time is None and re.fullmatch(r'\d{1,2}:\d{2}', clean_text):
                target_time = clean_text

            # 如果兩者都已經順利找到了，就可以提早跳出迴圈，不用繼續往下找了
            if target_float is not None and target_time is not None:
                break

    # 3. 【套用原本的傳回值格式】
    if target_float is not None and target_time is not None:
        return True, target_float, target_time
    else:
        return False, None, None

def run_adb_command(cmd):
    try:
        result = subprocess.run(['adb', 'shell'] + cmd.split(), capture_output=True, text=True)
        return result.stdout.strip()
    except Exception as e:
        print(f"[錯誤] 無法執行 ADB：{e}")
        return ""

def get_screen_info_from_device(device):
   
    """
   
    傳入已連接的 ADB device 實體，回傳解析度與密度。
    回傳值：
      - resolution: (width, height)
      - density: dpi
      - display_info: 從 dumpsys display 中解析出的 width, height, densityDpi
    """
    global resolution_width
    global resolution_height
    
    # 取得解析度
    wm_size_output = device.shell("wm size")
    match_size = re.search(r'(Override|Physical) size:\s*(\d+)x(\d+)', wm_size_output)
    resolution = (int(match_size.group(2)), int(match_size.group(3))) if match_size else None
    resolution_width = int(match_size.group(2))
    resolution_height = int(match_size.group(3))
    # 取得密度
    wm_density_output = device.shell("wm density")
    match_density = re.search(r'(Override|Physical) density:\s*(\d+)', wm_density_output)
    density = int(match_density.group(2)) if match_density else None

    # 從 dumpsys display 擷取更多資訊
    dumpsys_display = device.shell("dumpsys display")
    match_display_info = re.search(
        r'DisplayDeviceInfo\{.*?width=(\d+), height=(\d+).*?densityDpi=(\d+)',
        dumpsys_display,
        re.DOTALL
    )
    if match_display_info:
        display_width = int(match_display_info.group(1))
        display_height = int(match_display_info.group(2))
        display_density_dpi = int(match_display_info.group(3))
        display_info = {
            "width": display_width,
            "height": display_height,
            "densityDpi": display_density_dpi
        }
    else:
        display_info = None

    return resolution, density, display_info

def convert_xy_with_dpi(x_base, y_base):
    """
    將基準裝置 (1080x2400, 420dpi) 上量到的 UI 點位
    轉換為目前裝置上的實際 tap 座標
    """
    # 1️⃣ px → dp（抽象成 UI 單位）
    dp_x = x_base * 160 / BASE_DPI
    dp_y = y_base * 160 / BASE_DPI

    # 2️⃣ dp → 基準 px（標準化）
    norm_x = dp_x * BASE_DPI / 160
    norm_y = dp_y * BASE_DPI / 160
    # ↑ 這一步其實等於回到 x_base / y_base
    #   目的是讓你看清「dpi 不該單獨決定位置」

    # 3️⃣ 依解析度比例調整位置
    x_target = int(norm_x / BASE_WIDTH  * resolution_width)
    y_target = int(norm_y / BASE_HEIGHT * resolution_height)

    return x_target, y_target

def calculate_x(y):
    #2400,1483
    #2560,1774
    return round(1.81875 * y - 2882)

def calculate_x2(y):
    #2400,1592
    #2560,1846
    return round(1.5875 * y - 2218)

def find_element_by_text(device_id, target_text):
    #d = u2.connect(device_id)

    for el in d.xpath('//*').all():
        text = el.text
        if str(text) != "":
            #print("text:"+ str(text))
            bounds = el.attrib.get('bounds')
            if str(text).find(target_text) > -1:
                print(str(text) + " " + target_text + " " + "中了")
            if text and target_text in text:
                return el   # 找到就回傳元件

    return None  # 沒找到

def find_element_by_text2(device_id, target_text):
    # 確保連線到指定的裝置
    d = u2.connect(device_id)

    for el in d.xpath('//*').all():
        text = el.text
        if text:  # 確保 text 不是 None 或空字串
            text_str = str(text).strip() # 去除前後空白（視情況需要，可保留或刪除）
            
            # 改用完整比對 (==)
            if text_str == target_text:
                print(f"找到完全符合的文字: {text_str}")
                return el   # 找到就回傳元件

    return None  # 沒找到

def click_bounds(d, bounds_str):
    # 使用正規表達式抓出四個數字 [left, top][right, bottom]
    nums = re.findall(r'\d+', bounds_str)
    if len(nums) == 4:
        left, top, right, bottom = map(int, nums)
        # 計算中心點
        center_x = (left + right) // 2
        center_y = (top + bottom) // 2
        
        print(f"🎯 點擊中心點: ({center_x}, {center_y})")
        d.click(center_x, center_y)



def ReLoadShopee():
    # 關閉 Shopee
    device.shell(f"am force-stop {package_name}")
    print("Shopee 已停止")
    time.sleep(4.0)

    #clear_phone_memory()
    # 啟動 Shopee
    start_command = f"am start -n {package_name}/{activity_name}"
    output = device.shell(start_command)
    print(f"Shopee 已啟動，輸出：\n{output}")
    time.sleep(6.0)
        
    tap(device, str((resolution_width / 2) + 50) + " " + str((resolution_height) - 150))
    #tap(device, "545 2180 ")
    time.sleep(4.0)
    
    if resolution_width == 720 and resolution_height == 1560 and density == 280:#deviceid == "R58N10RXWVF":
        #tap(device, "600 203 ")
        #time.sleep(2.0)
        bounds = get_bounds_by_text(d, "直播短影音")
        if bounds:
            click_bounds(d, bounds)
            time.sleep(4.0)


    elif resolution_width == 1080 and resolution_height == 2400 and density == 420  : #deviceid == "46081JEKB10015"
        tap(device, "600 203 ")
        time.sleep(2.0)

    elif resolution_width == 1440 and resolution_height == 2560 and density == 640: #deviceid == "FA75V1802306": (1440, 2560)
        tap(device, "825 220 ")
        time.sleep(2.0)
    elif resolution_width == 1080 and resolution_height == 2400 and density == 480 : #(1080, 2400)  de824891  :
        tap(device, "620 170 ")
        time.sleep(2.0)
    elif resolution_width == 720 and resolution_height == 1600 and density == 320 : #(1080, 2400)  de824891  :
        tap(device, "620 170 ")
        time.sleep(2.0)
    else:
        tap(device, "600 203 ")
        time.sleep(2.0)
        
def get_bounds_by_text(d, text, timeout=1):
    try:
        el = d.xpath(f'//*[@text="{text}"]').get(timeout=timeout)
        if not el:
            return None
        return el.attrib.get('bounds')
    except:
        return None

def get_bounds_by_textcontains(d, text, timeout=1):
    try:
        # 使用 contains(@text, "你的文字") 來達到部分匹配的效果
        el = d.xpath(f'//*[contains(@text, "{text}")]').get(timeout=timeout)
        if not el:
            return None
        return el.attrib.get('bounds')
    except:
        return None
    
def Nextshow(temp):
    global nextsession
    global d
    
    #重啟Shopee
    ReLoadShopee()
    
    
        
    bound2 = get_bounds_by_text(d, "短影音")
    if bound2:
        click_bounds(d, bound2)
        time.sleep(4.0)

  

    #按下 直播
    if resolution_width == 720 and resolution_height == 1560 and density == 280:#deviceid == "R58N10RXWVF":
        time.sleep(5.0)
        tap(device, "500 603 ")
        time.sleep(2.0)

        bounds = get_bounds_by_text(d, "下一場次")
        if bounds:
            click_bounds(d, bounds)
        time.sleep(2.0)    
        bounds = get_bounds_by_text(d, "簽到")
        if bounds:
            click_bounds(d, bounds)
        time.sleep(2.0)    
        bounds = get_bounds_by_text(d, "領取")
        if bounds:
            click_bounds(d, bounds)
      


        Key_Return()
        time.sleep(2.0)   
        nextsession = 1
        
    elif resolution_width == 1080 and resolution_height == 2400 and density == 420  : #deviceid == "46081JEKB10015"
        tap(device, "500 203 ")
        time.sleep(2.0)

    elif resolution_width == 1440 and resolution_height == 2560 and density == 640: #deviceid == "FA75V1802306": (1440, 2560)
        tap(device, "585 220 ")
        time.sleep(4.0)
        
        tap(device, "585 820 ")
        time.sleep(2.0)
        
       
        bounds = get_bounds_by_text(d, "下一場次")
        if bounds:
            click_bounds(d, bounds)
        time.sleep(2.0)    
        bounds = get_bounds_by_text(d, "簽到")
        if bounds:
            click_bounds(d, bounds)
        time.sleep(2.0)    
        bounds = get_bounds_by_text(d, "領取")
        if bounds:
            click_bounds(d, bounds)
      


        Key_Return()
        nextsession = 1
    elif resolution_width == 1080 and resolution_height == 2400 and density == 480 : #(1080, 2400)  de824891  :
        tap(device, "445 195 ")
        time.sleep(2.0)
        
        tap(device, "445 780 ")
        time.sleep(2.0)
        
        start_point = (0, 260)  # 起始坐標 (x, y)
        end_point = (250, 500)    # 結束坐標 (x, y)
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = paddleocr_image(cropped_img)  
        if resulttext.find("下一場次") > -1 and nextsession == 0:

            tap(device, str("125") + " " + str("360"))
            time.sleep(3.0)
            if resolution_height > 2000:
                tap(device, str("860") + " " + str("1200"))
                # index = (resolution_height / 2)  - 10
                # tap(device, str(resolution_width - 240) + " " + str(index))
                time.sleep(5.0)
        
                tap(device, str("860") + " " + str("1900"))
                time.sleep(5.0)
            else:
                index = (resolution_height / 2)  - 80
                tap(device, str(resolution_width - 140) + " " + str(index))
                time.sleep(5.0)
        
                index = resolution_height  - 300
                tap(device, str(resolution_width - 140) + " " + str(index))
                time.sleep(5.0)

            Key_Return()
            nextsession = 1
    elif resolution_width == 720 and resolution_height == 1600 and density == 320 : #(1080, 2400)  de824891  :
        time.sleep(5.0)
        tap(device, "500 603 ")
        time.sleep(2.0)

        bounds = get_bounds_by_text(d, "下一場次")
        if bounds:
            click_bounds(d, bounds)
        time.sleep(2.0)    
        bounds = get_bounds_by_text(d, "簽到")
        if bounds:
            click_bounds(d, bounds)
        time.sleep(2.0)    
        bounds = get_bounds_by_text(d, "領取")
        if bounds:
            click_bounds(d, bounds)
      


        Key_Return()
        time.sleep(2.0)   
        nextsession = 1
    else:
        tap(device, "500 203 ")
        time.sleep(2.0)

   
    bounds = get_bounds_by_text(d, "直播短影音")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)
   
    bounds = get_bounds_by_text(d, "短影音")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)

    actionx = (resolution_width / 2 )
    actiony = (resolution_height / 3 )* 2
    click_action(d, actionx , actiony)

    # for el in d.xpath('//*').all():
    #   text = el.text
    #   print(text)

    bounds = get_bounds_by_text(d, "點擊以領取獎勵！")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)
    bounds = get_bounds_by_text(d, "點擊領取獎勵！")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)

        bounds = get_bounds_by_text(d, "簽到")
        if bounds:
            click_bounds(d, bounds)
            time.sleep(4.0)

    bounds = get_bounds_by_text(d, "觀看 1分鐘 獲得")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)
        bounds = get_bounds_by_text(d, "簽到")
        if bounds:
            click_bounds(d, bounds)
            time.sleep(4.0)

        bounds = get_bounds_by_text(d, "觀看")
        if bounds:
            click_bounds(d, bounds)
            time.sleep(4.0)

    bounds = get_bounds_by_text(d, "簽到")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)

    bounds = get_bounds_by_text(d, "立即簽到")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)

    bounds = get_bounds_by_text(d, "立即觀看")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)

    if resolution_width == 720 and resolution_height == 1560 and density == 280:#deviceid == "R58N10RXWVF":
        rangemax = 30
    elif resolution_width == 1440 and resolution_height == 2560 and density == 640: #deviceid == "FA75V1802306": (1440, 2560)
        rangemax = 30
    else:
        rangemax = 30
    for i in range(rangemax):
        #往下一筆 短影音
        swipe_start = '500 1300'
        swipe_end = '500 100'
        swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
        time.sleep(6.0)

        bounds = get_bounds_by_text(d, "簽到")
        if bounds:
            click_bounds(d, bounds)
            time.sleep(4.0)
        
        bounds = get_bounds_by_text(d, "立即簽到")
        if bounds:
            click_bounds(d, bounds)
            time.sleep(2.0)
        bounds = get_bounds_by_text(d, "點擊以領取")
        if bounds:
            click_bounds(d, bounds)
            time.sleep(2.0)
            

    
    time.sleep(2.0)
    actionx = (resolution_width / 2 )
    actiony = (resolution_height / 2 )
    click_action(d, actionx , actiony)
    time.sleep(2.0)
    #簽到
    bounds = get_bounds_by_text(d, "我的")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)
       

        bound2 = get_bounds_by_text(d, "我的蝦幣")
        if bound2:
            click_bounds(d, bound2)
            time.sleep(2.0)
            
            #actionx = (resolution_width / 2 )
            #actiony = (resolution_height / 2 ) + 100
            #click_action(d, actionx , actiony)
            #time.sleep(5.0)
            try:
                bound2 = get_bounds_by_textcontains(d, "完成簽到")
                if bound2:
                    click_bounds(d, bound2)
                    time.sleep(4.0)
            except Exception as e:
                print(f"[自動化警報] 觸發異常處理: {e}")

            Key_Return()
            time.sleep(5.0)

            Key_Return()
            time.sleep(5.0)

    #轉盤
    bounds = get_bounds_by_text(d, "我的")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)
                

        bound2 = get_bounds_by_text(d, "我的蝦幣")
        if bound2:
            click_bounds(d, bound2)
            time.sleep(4.0)
          
                    
            if resolution_width == 720 and resolution_height == 1560 and density == 280:#deviceid == "R58N10RXWVF":
                actionx = (resolution_width / 2 )
                actiony = (resolution_height / 3 ) * 2 - 100
                click_action(d, actionx , actiony)
                time.sleep(5.0)

                #滑動
                swipe_start = '500 1500'
                swipe_end = '500 500'
                swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                time.sleep(5.0)
                    
                actionx = 217
                actiony = 594
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                    
                actionx = 356
                actiony = 860
                click_action(d, actionx , actiony)
                time.sleep(5.0)

                Key_Return()
                time.sleep(5.0)

                Key_Return()
                time.sleep(5.0)

            elif resolution_width == 1440 and resolution_height == 2560 and density == 640: #deviceid == "FA75V1802306": (1440, 2560)
                actionx = (resolution_width / 2 )
                actiony = (resolution_height / 3 ) * 2
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                #滑動
                swipe_start = '500 1500'
                swipe_end = '500 500'
                swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                time.sleep(5.0)
                    
                swipe_start = '500 1500'
                swipe_end = '500 500'
                swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                time.sleep(5.0)
                
                swipe_start = '500 1500'
                swipe_end = '500 500'
                swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                time.sleep(5.0)

                actionx = 480
                actiony = 1930
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                    
                actionx = (resolution_width / 2 )
                actiony = (resolution_height / 3 ) * 2
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                Key_Return()
                time.sleep(5.0)

                Key_Return()
                time.sleep(5.0)


            elif resolution_width == 1080 and resolution_height == 2400 and density == 480: #deviceid == "FA75V1802306": (1440, 2560)
                actionx = (resolution_width / 2 )
                actiony = (resolution_height / 3 ) * 2
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                #滑動
                swipe_start = '500 1500'
                swipe_end = '500 500'
                swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                time.sleep(5.0)
                    
                #swipe_start = '500 1500'
                #swipe_end = '500 500'
                #swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                #time.sleep(5.0)
                
                #swipe_start = '500 1500'
                #swipe_end = '500 500'
                #swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                #time.sleep(5.0)

                actionx = 333
                actiony = 1887
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                    
                actionx = (resolution_width / 2 )
                actiony = ((resolution_height / 3 ) * 2 )- 200
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                Key_Return()
                time.sleep(5.0)

                Key_Return()
                time.sleep(5.0)

            elif resolution_width == 720 and resolution_height == 1600 and density == 320: #deviceid == "FA75V1802306": (1440, 2560)
                actionx = (resolution_width / 2 )
                actiony = (resolution_height / 3 ) * 2
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                #滑動
                swipe_start = '500 1500'
                swipe_end = '500 500'
                swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                time.sleep(5.0)
                
                actionx = 217
                actiony = 1281
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                    
                actionx = (resolution_width / 2 )
                actiony = ((resolution_height / 3 ) * 2 )- 200
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                Key_Return()
                time.sleep(5.0)

                Key_Return()
                time.sleep(5.0)

                
            Key_Return()
            time.sleep(5.0)
            # Key_Return()
            # time.sleep(5.0)
            # Key_Return()

    #寶箱
    bounds = get_bounds_by_text(d, "我的")
    if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)
                

        bound2 = get_bounds_by_text(d, "我的蝦幣")
        if bound2:
            click_bounds(d, bound2)
            time.sleep(4.0)  
            
            #滑動
            swipe_start = '500 500'
            swipe_end = '500 1500'
            swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
            time.sleep(5.0)

            #滑動
            swipe_start = '500 1500'
            swipe_end = '500 500'
            swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
            time.sleep(5.0)
            
            if resolution_width == 720 and resolution_height == 1560 and density == 280:#deviceid == "R58N10RXWVF":
                actionx = 357
                actiony = 209
                click_action(d, actionx , actiony)
                time.sleep(5.0)


            elif resolution_width == 1440 and resolution_height == 2560 and density == 640: #deviceid == "FA75V1802306": (1440, 2560)
                actionx = 730
                actiony = 2055
                click_action(d, actionx , actiony)
                time.sleep(5.0)

            elif resolution_width == 1080 and resolution_height == 2400 and density == 480: #deviceid == "FA75V1802306": (1440, 2560)
                actionx = 730
                actiony = 2055
                click_action(d, actionx , actiony)
                time.sleep(5.0)
            elif resolution_width == 720 and resolution_height == 1600 and density == 320:#deviceid == "R58N10RXWVF":
                #滑動
                swipe_start = '500 1400'
                swipe_end = '500 400'
                swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                time.sleep(5.0)
            
                actionx = 357
                actiony = 391
                click_action(d, actionx , actiony)
                time.sleep(5.0)
                
            
            Key_Return()
            time.sleep(5.0)
            
            Key_Return()
            time.sleep(5.0)
            

def judgment(temp):
    global jump
    global resolution_width
    global resolution_height
    global dpi
    global ErrorCount
    global TotalCount
    global LimitTotalCount
    global BaseJump
    global nextsession
    global d
    # 截圖並裁剪 A20 存取手機
    if resolution_width == 720 and resolution_height == 1560 and density == 280:#deviceid == "R58N10RXWVF":
        start_point = (475, 1350)  # 起始坐標 (x, y)
        end_point = (594, 1410)    # 結束坐標 (x, y)
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = paddleocr_image(cropped_img)    
        if resulttext.find("允許")  > -1 :
            tap(device, str(534) + " " + str(1380))
            
        # 截圖並裁剪 偵測X 去按下
        if resolution_width == 720 and resolution_height == 1560:
            start_point = (250, 1300)  # 起始坐標 (x, y)
            end_point = (350, 1450)    # 結束坐標 (x, y)
        else:
            start_point = (480, 1780)  # 起始坐標 (x, y)
            end_point = (640, 1900)    # 結束坐標 (x, y)

        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = ddddocr_image(cropped_img)  
        #resulttext2 = pytesseract_image_Chitra(cropped_img)  
        if resulttext.find("x") > -1 or resulttext.find("大") > -1 or resulttext.find("十") > -1:
            index = 1800 
            tap(device, str(resolution_width / 2) + " " + str(index))

        # 截圖並裁剪 偵測X 去按下
        if resolution_width == 720 and resolution_height == 1560:
            start_point = (250, 1300)  # 起始坐標 (x, y)
            end_point = (350, 1450)    # 結束坐標 (x, y)
        else:
            start_point = (480, 1730)  # 起始坐標 (x, y)
            end_point = (640, 1850)    # 結束坐標 (x, y)


        # 截圖並裁剪
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = ddddocr_image(cropped_img)  
        #resulttext2 = pytesseract_image_Chitra(cropped_img)  
        if resulttext.find("x") > -1 or resulttext.find("大") > -1 or resulttext.find("十") > -1:
            index = 1800 
            tap(device, str(resolution_width / 2) + " " + str(index))
            
        #tap(device, str(344) + " " + str(1070))

        #tap(device, str(375) + " " + str(975))
        #Key_Return()

        

    elif resolution_width == 1080 and resolution_height == 2400 and density == 420  : #deviceid == "46081JEKB10015"
        start_point = (380, 1500)  # 起始坐標 (x, y)
        end_point = (740, 1650)    # 結束坐標 (x, y)
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = paddleocr_image(cropped_img)    
        if resulttext.find("簽到")  > -1 or resulttext.find("立即到")  > -1 or resulttext.find("立即")  > -1:
            tap(device, str(560) + " " + str(1575 ))        
    # 截圖並裁剪 HTC手機 無法充電的提示
    elif resolution_width == 1440 and resolution_height == 2560 and density == 640: #deviceid == "FA75V1802306": (1440, 2560)
        start_point = (1050, 1550)  # 起始坐標 (x, y)
        end_point = (1300, 1700)    # 結束坐標 (x, y)
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = paddleocr_image(cropped_img)    
        if resulttext.find("確定")  > -1 :
            tap(device, str(1175) + " " + str(1625))
            
        start_point = (530, 1780)  # 起始坐標 (x, y)
        end_point = (930, 1980)    # 結束坐標 (x, y)
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = paddleocr_image(cropped_img)    
        if resulttext.find("簽到")  > -1 or resulttext.find("立即到")  > -1 or resulttext.find("打開到")  > -1:
            tap(device, str(734) + " " + str(1880 ))        
        
   
    # 截圖並裁剪 VIVO手機 無法充電的提示
    elif resolution_width == 1080 and resolution_height == 2400 and density == 480 : #(1080, 2400)  de824891  :
        start_point = (380, 2080)  # 起始坐標 (x, y)
        end_point = (750, 2250)    # 結束坐標 (x, y)
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = paddleocr_image(cropped_img)    
        if resulttext.find("確定")  > -1 :
            tap(device, str(565) + " " + str(2165))
            
        # 截圖並裁剪 偵測X 去按下
        if resolution_width == 720 and resolution_height == 1560:
            start_point = (250, 1300)  # 起始坐標 (x, y)
            end_point = (350, 1450)    # 結束坐標 (x, y)
        else:
            start_point = (480, 1780)  # 起始坐標 (x, y)
            end_point = (640, 1900)    # 結束坐標 (x, y)

        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = ddddocr_image(cropped_img)  
        #resulttext2 = pytesseract_image_Chitra(cropped_img)  
        if resulttext.find("x") > -1 or resulttext.find("大") > -1 or resulttext.find("十") > -1:
            index = 1800 
            tap(device, str(resolution_width / 2) + " " + str(index))

        # 截圖並裁剪 偵測X 去按下
        if resolution_width == 720 and resolution_height == 1560:
            start_point = (250, 1300)  # 起始坐標 (x, y)
            end_point = (350, 1450)    # 結束坐標 (x, y)
        else:
            start_point = (480, 1730)  # 起始坐標 (x, y)
            end_point = (640, 1850)    # 結束坐標 (x, y)


        # 截圖並裁剪
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = ddddocr_image(cropped_img)  
        #resulttext2 = pytesseract_image_Chitra(cropped_img)  
        if resulttext.find("x") > -1 or resulttext.find("大") > -1 or resulttext.find("十") > -1:
            index = 1800 
            tap(device, str(resolution_width / 2) + " " + str(index))
            
    elif resolution_width == 720 and resolution_height == 1600 and density == 320:#deviceid == "R58N10RXWVF":
        start_point = (475, 1350)  # 起始坐標 (x, y)
        end_point = (594, 1410)    # 結束坐標 (x, y)
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = paddleocr_image(cropped_img)    
        if resulttext.find("允許")  > -1 :
            tap(device, str(534) + " " + str(1380))
            
        # 截圖並裁剪 偵測X 去按下
        if resolution_width == 720 and resolution_height == 1600:
            start_point = (250, 1300)  # 起始坐標 (x, y)
            end_point = (350, 1450)    # 結束坐標 (x, y)
        else:
            start_point = (480, 1780)  # 起始坐標 (x, y)
            end_point = (640, 1900)    # 結束坐標 (x, y)

        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = ddddocr_image(cropped_img)  
        #resulttext2 = pytesseract_image_Chitra(cropped_img)  
        if resulttext.find("x") > -1 or resulttext.find("大") > -1 or resulttext.find("十") > -1:
            index = 1800 
            tap(device, str(resolution_width / 2) + " " + str(index))

        # 截圖並裁剪 偵測X 去按下
        if resolution_width == 720 and resolution_height == 1600:
            start_point = (250, 1300)  # 起始坐標 (x, y)
            end_point = (350, 1450)    # 結束坐標 (x, y)
        else:
            start_point = (480, 1730)  # 起始坐標 (x, y)
            end_point = (640, 1850)    # 結束坐標 (x, y)


        # 截圖並裁剪
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = ddddocr_image(cropped_img)  
        #resulttext2 = pytesseract_image_Chitra(cropped_img)  
        if resulttext.find("x") > -1 or resulttext.find("大") > -1 or resulttext.find("十") > -1:
            index = 1800 
            tap(device, str(resolution_width / 2) + " " + str(index))
            
        #tap(device, str(344) + " " + str(1070))

        #tap(device, str(375) + " " + str(975))
        #Key_Return()

        

    else:
        # 截圖並裁剪 偵測X 去按下
        if resolution_width == 720 and resolution_height == 1560:
            start_point = (250, 1300)  # 起始坐標 (x, y)
            end_point = (350, 1450)    # 結束坐標 (x, y)
        else:
            start_point = (480, 1780)  # 起始坐標 (x, y)
            end_point = (640, 1900)    # 結束坐標 (x, y)

        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = ddddocr_image(cropped_img)  
        #resulttext2 = pytesseract_image_Chitra(cropped_img)  
        if resulttext.find("x") > -1 or resulttext.find("大") > -1 or resulttext.find("十") > -1:
            index = 1800 
            tap(device, str(resolution_width / 2) + " " + str(index))

        # 截圖並裁剪 偵測X 去按下
        if resolution_width == 720 and resolution_height == 1560:
            start_point = (250, 1300)  # 起始坐標 (x, y)
            end_point = (350, 1450)    # 結束坐標 (x, y)
        else:
            start_point = (480, 1730)  # 起始坐標 (x, y)
            end_point = (640, 1850)    # 結束坐標 (x, y)


        # 截圖並裁剪
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)
        resulttext = ddddocr_image(cropped_img)  
        #resulttext2 = pytesseract_image_Chitra(cropped_img)  
        if resulttext.find("x") > -1 or resulttext.find("大") > -1 or resulttext.find("十") > -1:
            index = 1800 
            tap(device, str(resolution_width / 2) + " " + str(index))
            
    
    if d(resourceId="com.shopee.tw.dfpluginshopee7:id/ic_close").exists:
        #print("發現蝦皮關閉按鈕，正在點擊...")
        d(resourceId="com.shopee.tw.dfpluginshopee7:id/ic_close").click()
        #allspace =False
    if d(resourceId="com.shopee.tw.dfpluginshopee7:id/img_close").exists:
        #print("發現蝦皮關閉按鈕，正在點擊...")
        d(resourceId="com.shopee.tw.dfpluginshopee7:id/img_close").click()

    # 優先尋找插頁廣告專屬的關閉按鈕
    if d(description="Interstitial close button").exists:
        print("找到插頁廣告 X 按鈕，執行關閉！")
        d(description="Interstitial close button").click()

    # 如果找不到，試試看另一個普通的 Close 按鈕
    elif d(description="Close").exists:
        print("找到一般 X 按鈕，執行關閉！")
        d(description="Close").click()

    else:
        print("目前畫面中沒有看到關閉按鈕")
            
    ele = find_element_by_text(device_id,"關注主播參加活動")     
    if ele is not None :
        Key_Return()

    ele = find_element_by_text(device_id,"未獲得寵粉紅包雨獎勵")     
    if ele is not None :
        Key_Return()
    
    #bounds = get_bounds_by_text(d, "驗證")
    #if bounds:
       #Key_Return()
       
       
    ele = find_element_by_text(device_id,"允許存取手機資料嗎？")     
    if ele is not None :
        ele2 = find_element_by_text(device_id,"允許")     
        if ele2 is not None :
            bounds = ele.attrib.get('bounds')
            click_bounds(d, bounds)
 
    ele2 = find_element_by_text(device_id,"再試一次")     
    if ele2 is not None :
        bounds = ele.attrib.get('bounds')
        click_bounds(d, bounds)

    ele2 = find_element_by_text(device_id,"請再試一次")     
    if ele2 is not None :
        bounds = ele.attrib.get('bounds')
        click_bounds(d, bounds)
        
    ele2 = find_element_by_text(device_id,"刷新")     
    if ele2 is not None :
        bounds = ele.attrib.get('bounds')
        click_bounds(d, bounds)
        
    ele2 = find_element_by_text(device_id,"OK")     
    if ele2 is not None :
        bounds = ele.attrib.get('bounds')
        click_bounds(d, bounds)
            
    bounds = get_bounds_by_text(d, "明天再來")
    if bounds:
        nums = re.findall(r'\d+', bounds)
        if len(nums) == 4:
            left, top, right, bottom = map(int, nums)
            # 計算中心點
            center_x = (left + right) // 2
            center_y = (top + bottom) // 2
                     
            option_position = str(center_x) + ' ' + str(center_y - 50)
            tap(device, option_position) 
                
    time.sleep(2.0)    
    
    try:

        ele = find_element_by_text(device_id,"參加")     
        if ele is not None :
            text = ele.text
            bounds = ele.attrib.get('bounds')
            click_bounds(d, bounds)
            time.sleep(2.0)

            #nums = re.findall(r'\d+', bounds)
            #if len(nums) == 4:
            #    left, top, right, bottom = map(int, nums)
            #    # 計算中心點
            #    center_x = (left + right) // 2
            #    center_y = (top + bottom) // 2
            
            #    option_position = str(center_x) + ' ' + str(center_y -50) 
            #    tap(device, option_position) 

            ele2 = find_element_by_text(device_id,"幸運轉盤")     
            if ele2 is not None :

                time.sleep(2.0)
                ele3 = find_element_by_text(device_id,"關注")     
                if ele3 is not None :
                    text = ele3.text
                    bounds = ele3.attrib.get('bounds')
                    click_bounds(d, bounds)
                    time.sleep(2.0)
                

               # 截圖並裁剪
                start_point = ((resolution_width / 2 ) - 150, (resolution_height / 2 ) - 250)  # 起始坐標 (x, y)
                end_point = ((resolution_width / 2 ) + 150, (resolution_height / 2 ) + 50)    # 結束坐標 (x, y)

                img = capture_screenshot(device)
                cropped_img = crop_image(img, start_point, end_point)
                resulttext = paddleocr_image(cropped_img)  

                actionx = (resolution_width / 2 )
                actiony = (resolution_height / 2 ) -100
                click_action(d, actionx , actiony)
              
                ele3 = find_element_by_text2(device_id,"關注")     
                if ele3 is not None :
                    text = ele3.text
                    bounds = ele3.attrib.get('bounds')
                    click_bounds(d, bounds)
                    time.sleep(2.0)

                time.sleep(8.0)
               
            ele2 = find_element_by_text2(device_id,"關注")     
            if ele2 is not None :
                text = ele2.text
                bounds = ele2.attrib.get('bounds')
                click_bounds(d, bounds)
                time.sleep(2.0)

            actionx = resolution_width / 2
            actiony = (resolution_height / 2) - 100

            for _ in range(5):
                click_action(d, actionx, actiony)

            time.sleep(4.0)
            ele2 = find_element_by_text2(device_id,"OK")     
            if ele2 is not None :
                text = ele2.text
                bounds = ele2.attrib.get('bounds')
                click_bounds(d, bounds)
                time.sleep(2.0)

            d.press("back")

    #     ele = find_element_by_text(device_id,"參加")     
    #     if ele is not None :
                
    #         bounds = ele.attrib.get('bounds')
            
    #         time.sleep(random.uniform(1, 10))
    #         click_bounds(d, bounds)
    #         time.sleep(4.0)

    #         start_point = (262, 800)  # 起始坐標 (x, y)
    #         end_point = (880, 1350)    # 結束坐標 (x, y)
      
    #         # 截圖並裁剪
    #         img = capture_screenshot(device)
    #         cropped_img = crop_image(img, start_point, end_point)
    #         resulttext = paddleocr_image(cropped_img) 
                  
    #         if resulttext.find("手機號碼") > -1:
    #             index = (resolution_height / 2 ) + 100
    #             tap(device, str(resolution_width / 4) + " " + str(index))
    #             time.sleep(3.0)

               
                
                  
    #         index = (resolution_height / 2 ) - 100
    #         tap(device, str(resolution_width / 2) + " " + str(index))
    #         time.sleep(12.0)

    #         index = (resolution_height / 2 ) + 100
    #         tap(device, str((resolution_width / 2) + 200) + " " + str(index))
    #         time.sleep(12.0)

    #         index = (resolution_height / 2 ) + 282
    #         tap(device, str(resolution_width / 2) + " " + str(index))
    #         time.sleep(2.0)

        
    except ValueError:
       
         print("轉盤有錯誤")
            
    try:
        ele = find_element_by_text(device_id,"未獲得寵粉紅包雨獎勵")     
        if ele is not None :
            #text = el.text
            #bounds = el.attrib.get('bounds')
            #click_bounds(d, bounds)
            d.press("back")
            time.sleep(1.0)
    except ValueError:
       
         print("搶紅包")

    #判斷數值
    if resolution_width == 720 and resolution_height == 1560:
        start_point = (400+ Leftspace, 100)  # 起始坐標 (x, y)
        end_point = (700+ Leftspace, 1050)    # 結束坐標 (x, y)
    elif resolution_width == 720 and resolution_height == 1600:
        start_point = (400+ Leftspace, 100)  # 起始坐標 (x, y)
        end_point = (700+ Leftspace, 1050)    # 結束坐標 (x, y)
        
    else:
        start_point = (700+ Leftspace, 300)  # 起始坐標 (x, y)
        end_point = (1050+ Leftspace, 1350)    # 結束坐標 (x, y)

    # 截圖並裁剪
    img = capture_screenshot(device)
    cropped_img = crop_image(img, start_point, end_point)
    resulttext = paddleocr_image(cropped_img)  

    if resulttext.find("領取")  > -1 or resulttext.find("领取")  > -1 :
        turn_on_screen()
       
        ele = find_element_by_text(device_id,"領取")     
        if ele is not None :
            
            time.sleep(3.0)            

            ele = find_element_by_text(device_id,"領取")     
            if ele is not None :
                bounds = ele.attrib.get('bounds')
            
                time.sleep(random.uniform(1, 10))
                click_bounds(d, bounds)
                time.sleep(2.0) 
                
                   
                if d(resourceId="com.shopee.tw.dfpluginshopee7:id/ic_close").exists:
                    #print("發現蝦皮關閉按鈕，正在點擊...")
                    d(resourceId="com.shopee.tw.dfpluginshopee7:id/ic_close").click()
                    #allspace =False
                if d(resourceId="com.shopee.tw.dfpluginshopee7:id/img_close").exists:
                    #print("發現蝦皮關閉按鈕，正在點擊...")
                    d(resourceId="com.shopee.tw.dfpluginshopee7:id/img_close").click()
                    
                if resolution_width == 720 and resolution_height == 1560:
                    index = 935 
                    tap(device, str(365) + " " + str(index))
                elif resolution_width == 720 and resolution_height == 1600:
                    index = 935 
                    tap(device, str(365) + " " + str(index))
                elif (resolution_height < 2400):
                    index = 1360 
                    tap(device, str(542) + " " + str(index))
                else:
                    index = 1400 + (abs(2380 - resolution_height) * 2)
                    tap(device, str(resolution_width / 2) + " " + str(index))
                    
                time.sleep(4.0)
            
                TotalCount = int(TotalCount) + 1
                SettingReader.setSetting("base",deviceid + "TotalCount", str(TotalCount) )
                log("領取一筆")

            else:
                return "wait"
        try:
            ele = find_element_by_text(device_id,"参加")     
            if ele is not None :
                
                bounds = ele.attrib.get('bounds')
            
                time.sleep(random.uniform(1, 10))
                click_bounds(d, bounds)
                time.sleep(4.0)

                start_point = (262, 800)  # 起始坐標 (x, y)
                end_point = (880, 1350)    # 結束坐標 (x, y)
      
                # 截圖並裁剪
                img = capture_screenshot(device)
                cropped_img = crop_image(img, start_point, end_point)
                resulttext = paddleocr_image(cropped_img) 
                  
                if resulttext.find("手機號碼") > -1:
                    index = (resolution_height / 2 ) + 100
                    tap(device, str(resolution_width / 4) + " " + str(index))
                    time.sleep(3.0)

               
                
                  
                index = (resolution_height / 2 ) - 100
                tap(device, str(resolution_width / 2) + " " + str(index))
                time.sleep(12.0)

                index = (resolution_height / 2 ) + 100
                tap(device, str((resolution_width / 2) + 200) + " " + str(index))
                time.sleep(12.0)

                index = (resolution_height / 2 ) + 282
                tap(device, str(resolution_width / 2) + " " + str(index))
                time.sleep(2.0)

        
        except ValueError:
       
            print("轉盤有錯誤")
            
        #下一場次
        bounds = get_bounds_by_text(d, "下一場次")
        if bounds:
            click_bounds(d, bounds)
            time.sleep(2.0) 
            bounds = get_bounds_by_text(d, "簽到")
            if bounds:
                click_bounds(d, bounds)
                time.sleep(2.0)    
            bounds = get_bounds_by_text(d, "領取")
            if bounds:
                click_bounds(d, bounds)
            Key_Return()


        
        return "next"
            #return "ok"

        
        #if (device_id == "FA75V1802306"):
        #    tap(device, str(resolution_width - 106) + " " + str(index))
        #    time.sleep(3.0)
        #    index = 1732
        #    tap(device, "780 "+ str(index))
        #    time.sleep(3.0)
        #else:
        #    tap(device, str(984 + Leftspace) + " " + str(index))
        #    time.sleep(4.0)
      
        #    index = 1473
        #    tap(device, str(554 + Leftspace) + " " + str(index))
        #    time.sleep(4.0)
        return "next"
        #return "ok"
               
        
       
    elements = d.xpath('//*').all()
    valid, value, time2 = validate_block(elements)
    if valid:
        print("數值：", value)
        print("時間：", time2)
        ErrorCount = 0
        
        # 將 MM:SS 轉換為「總分鐘」
        minutes, seconds = map(int, time2.split(":"))
        wait_minutes = minutes + seconds / 60.0
        wait_sec = int(wait_minutes * 60)
        # 計算每分鐘收益
        value_per_minute = value / wait_minutes

        # 設定門檻值（你可以調整這個值）
        threshold = 0.02857

        # 顯示資訊
        print(f"數值：{value}")
        print(f"時間：{time2}（約 {wait_minutes:.2f} 分鐘）")
        print(f"每分鐘收益：{value_per_minute:.4f}")

        # 判斷是否執行
        if value_per_minute >= threshold:
            print("✅ 值得執行！")
        else:
            print("❌ 不值得執行")
            return "next"
            
        if value_per_minute >= threshold:
            print("每分鐘收益 值得執行")
            
            if resolution_width == 720 and resolution_height == 1560:
                start_point = (500+ Leftspace, 100+jump)  # 起始坐標 (x, y)
                end_point = (700+ Leftspace, 200+jump)    # 結束坐標 (x, y)
            elif resolution_width == 720 and resolution_height == 1600:
                start_point = (500+ Leftspace, 100+jump)  # 起始坐標 (x, y)
                end_point = (700+ Leftspace, 200+jump)    # 結束坐標 (x, y)
            
            elif resolution_width == 1080 and resolution_height == 2400 and density == 480:
                start_point = (800+ Leftspace, 200+jump)  # 起始坐標 (x, y)
                end_point = (1050+ Leftspace, 450+jump)    # 結束坐標 (x, y)
            else:
                start_point = (800+ Leftspace, 280+jump)  # 起始坐標 (x, y)
                end_point = (1050+ Leftspace, 420+jump)    # 結束坐標 (x, y)

            print("比對领取" + " " + str(jump))
            # 截圖並裁剪
            elements = d.xpath('//*').all()
            valid, value, time2 = validate_block(elements)
            if valid :
                print("找到數值或是時間")
                for _ in range(wait_sec):

                    time.sleep(1)
                    wait_sec = wait_sec -1
                    print("還剩下" + str(wait_sec) + "秒")

            else:
                jump = jump + dpi
                    
                if jump > 650:
                    return "next"


            return "wait"
        else:
            print("數值小於 0.2")

            return "next"
    else:
        print("解析蝦皮和時間錯誤")
        ErrorCount = ErrorCount + 1
        if (ErrorCount < 2):
            
            return "wait"
        else:
            return "next"
   
def _load_records() -> dict:
    """讀取所有事件的發送記錄"""
    if not LAST_SEND_FILE.exists():
        return {}
    try:
        content = LAST_SEND_FILE.read_text(encoding="utf-8").strip()
        return json.loads(content) if content else {}
    except Exception:
        return {}

def _save_records(records: dict):
    """將記錄寫入檔案"""
    try:
        LAST_SEND_FILE.write_text(
            json.dumps(records, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
    except Exception as e:
        print(f"寫入發送記錄失敗: {e}")

def already_sent_today(event_key: str) -> bool:
    """檢查指定事件今天是否已經發送過"""
    records = _load_records()
    last_date = records.get(event_key)
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    return last_date == today

def mark_sent_today(event_key: str):
    """記錄指定事件今天已發送"""
    records = _load_records()
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    records[event_key] = today
    _save_records(records)

def send_line_message(msg: str):
     url = "https://api.line.me/v2/bot/message/push"
     headers = {
         "Content-Type": "application/json",
         "Authorization": f"Bearer {CHANNEL_ACCESS_TOKEN}",
     }
     payload = {
         "to": TO_USER_ID,
         "messages": [
             {"type": "text", "text": msg}
         ]
     }

     r = requests.post(url, headers=headers, json=payload, timeout=10)
     r.raise_for_status()
     print(f"發送 LINE 訊息: {msg}")
     # 真正成功送出後才 mark_sent_today()

def get_android_battery_level():
    """透過 ADB 取得 Android 手機目前電量 (0-100)，失敗時拋出例外"""
    try:
        # 執行 ADB dumpsys battery 指令
        result = subprocess.run(
            ["adb", "-s", device_id , "shell", "dumpsys", "battery"],
           
            capture_output=True,
            text=True,
            check=True
        )
        # 解析輸出中的 level 欄位 (例如: "  level: 85")
        match = re.search(r"level:\s*(\d+)", result.stdout)
        if match:
            return int(match.group(1))
        raise RuntimeError("無法從 ADB 輸出解析電量資訊")
    except Exception as e:
        raise RuntimeError(f"ADB 取得電量失敗: {e}")

def check_battery_and_notify():
    try:
        battery_level = get_android_battery_level()
        print(f"目前手機電量: {battery_level}%")

        # 當電量小於 90% 時觸發通知
        if battery_level < 90:
            if not already_sent_today("low_battery"):
                try:
                    send_line_message(f"⚠️ 手機電量過低通知：{device_id}目前電量僅剩 {battery_level}%，請盡速充電。")
                    mark_sent_today("low_battery")
                    #time.sleep(360.0)
                except Exception as line_ex:
                    print(f"LINE 發送失敗: {line_ex}")
            else:
                print("今天已經發過電量警告，不再重複發送。")

    except Exception as ex:
        err_msg = str(ex)
        print(f"檢測過程發生錯誤: {err_msg}")
        
        # 設備未連接或找不到指令時的處理
        if "not found" in err_msg or "device" in err_msg:
            if not already_sent_today("connection_error"):
                try:
                    send_line_message(f"系統錯誤通知：{device_id} 無法連線至手機 - {err_msg}")
                    mark_sent_today("connection_error")
                    #time.sleep(360.0)
                except Exception as line_ex:
                    print(f"LINE 發送失敗: {line_ex}")

if __name__ == '__main__':
  
  DBConnect = SQLConnect.DBConnect()

  sql_cmd = "select * from Parameter where ParameterId = N'CHANNEL_ACCESS_TOKEN'"
  DBConnect.ConnectDB()
  DLflag = DBConnect.GetDataTable(sql_cmd)

  CHANNEL_ACCESS_TOKEN = DLflag[0][5]

  sql_cmd = "select * from Parameter where ParameterId = N'TO_USER_ID'"
  DLflag = DBConnect.GetDataTable(sql_cmd)

  TO_USER_ID  = DLflag[0][5]

  DBConnect.close()
  

  
  goflag = 0
  #deviceid = "R58N10RXWVF"
  #deviceid = "FA75V1802306"
  #deviceid = "de824891"
  #deviceid = "46081JEKB10015"
  #deviceid = "CTLGAD3852600256"
  deviceid = "ZT6LOZVKI7BUV4YD"
  
  if len(sys.argv) > 1:
        print("你輸入的參數如下：")
        for i, arg in enumerate(sys.argv[1:], start=1):
            print(f"參數 {i}：{arg}")
        deviceid = str(sys.argv[1])
  else:
    print("沒有輸入任何參數")
  
 
  adb_init(deviceid)
  device, client = connect(deviceid)
  device_id = device.serial
  jump = 150
  BaseJump = 0
  Leftspace = 0
  dpi = 10

  #解析度（wm size）：(1080, 2400) 螢幕密度（wm density）：480 dpi de824891
  #解析度（wm size）：(1080, 2400) 螢幕密度（wm density）：420 dpi 46081JEKB10015
  #解析度（wm size）：(1440, 2560) 螢幕密度（wm density）：640 dpi FA75V1802306
  #解析度（wm size）：(1080, 2280) 螢幕密度（wm density）：420 dpi

  resolution, density, display_info = get_screen_info_from_device(device)

  print(f"解析度（wm size）：{resolution}")
  print(f"螢幕密度（wm density）：{density} dpi")
  if display_info:
    print(f"從 dumpsys display：{display_info['width']}x{display_info['height']}, {display_info['densityDpi']} dpi")
    
  d = u2.connect(device_id)
  
  for el in d.xpath('//*').all():
    text = el.text
    print(text)
  if (resolution_width == 1440):
      Leftspace = 340
  if (density >= 640):
      dpi = 20

  if (resolution_height > 2000 and density == 640):
       jump = 300

  if (resolution_height > 2000 and density == 480):
       jump = 200
  # #錯誤視窗判斷
  # Shopee 的包名與主 Activity
  package_name = "com.shopee.tw"
  activity_name = "com.shopee.app.ui.home.HomeActivity_"
  
  Shopeecount = 0
  ErrorCount = 0
  
  LimitTotalCount = SettingReader.getSetting("base",deviceid + "LimitTotalCount")
  if LimitTotalCount == '':
      LimitTotalCount = 80
      SettingReader.setSetting("base",deviceid + "LimitTotalCount", LimitTotalCount )

  TotalCount = SettingReader.getSetting("base",deviceid + "TotalCount")
  if TotalCount == '':
      TotalCount = 0
      SettingReader.setSetting("base",deviceid + "TotalCount", TotalCount )
  TotalCount = int(TotalCount)
  

  today = datetime.date.today()
  yesterday = today - datetime.timedelta(days=1)
  
  (xpoint,ypoint) =convert_xy_with_dpi(130,430);

  ReLoadShopee()
  Shopeecount = 0

  bounds = get_bounds_by_text(d, "直播")
  if bounds:
        click_bounds(d, bounds)
        time.sleep(4.0)


  for i in range(99999999):
    try:

        #check_battery_and_notify();
        current_date = str(datetime.date.today())
        getdate = SettingReader.getSetting("base",deviceid + "date")
    
        TotalCount = SettingReader.getSetting("base",deviceid + "TotalCount")
    
        # 如果是空字串，給預設值 0
        if TotalCount == "" or TotalCount is None:
            TotalCount = 0
            SettingReader.setSetting("base",deviceid + "TotalCount", TotalCount )
    
        if getdate != current_date:
            TotalCount = 0
            SettingReader.setSetting("base",deviceid + "TotalCount", TotalCount )
            SettingReader.setSetting("base",deviceid + "date", current_date )
            adb_init(deviceid)
        
        now = datetime.datetime.now().time()

        start_time = datetime.time(23, 58)    # 05:00
        end_time   = datetime.time(23, 59)   # 05:30

        if start_time <= now <= end_time:
            if not already_sent_today("NowTotalCount "):
                try:
                    send_line_message(f"TotalCount：{device_id}目前 今天處理了 {TotalCount} 筆資料。")
                    mark_sent_today("NowTotalCount")
                    #time.sleep(360.0)
                except Exception as line_ex:
                    print(f"LINE 發送失敗: {line_ex}")
            else:
                print("今天已經發過資料處理，不再重複發送。")

        start_time = datetime.time(5, 20)    # 05:00
        end_time   = datetime.time(5, 30)   # 05:30

        # ✅ 只有在 05:00~05:30 之間
        if start_time <= now <= end_time:
            TotalCount = 0
            SettingReader.setSetting("base",deviceid + "TotalCount", TotalCount )
            SettingReader.setSetting("base",deviceid + "date", current_date )
            adb_init(deviceid)

        #check_garbage_objects()
        #print_memory_usage()
        turn_off_screen()
        if Shopeecount > 10:  # 如果 i 是 10 的倍數
            print(f"第 {i} 次操作：重啟 Shopee App")
        
           
            ReLoadShopee()
            # tap(device, "740 190 ")
            # time.sleep(3.0)
        
            # tap(device, "322 1263 ")
            # time.sleep(1.0)
            Shopeecount = 0
            bound2 = get_bounds_by_text(d, "直播")
            if bound2:
                click_bounds(d, bound2)
                time.sleep(4.0)

                actionx = resolution_width / 2
                actiony = (resolution_height / 2) - 100
                click_action(d, actionx, actiony)
        
        start_time = datetime.time(8, 0)    # 08:00
        end_time   = datetime.time(13, 50)   # 11:00 datetime.time(13, 50)
        # ✅ 只有在 08:00~11:00 之間
        if start_time <= now <= end_time:
            #進行
            Nextshow(0)


        now = datetime.datetime.now()
        now_time = now.time()
        weekday = now.weekday()  # 0 = 星期一, 6 = 星期日

        # 定義每天的禁止執行時間區段（start_time, end_time）
        restricted_times = {
            0: (datetime.time(1, 0), datetime.time(14, 0)),   # 星期一
            1: (datetime.time(1, 0), datetime.time(14, 0)),   # 星期二
            2: (datetime.time(1, 0), datetime.time(14, 0)),   # 星期三
            3: (datetime.time(1, 0), datetime.time(14, 0)),   # 星期四
            4: (datetime.time(1, 0), datetime.time(14, 0)),   # 星期五
            5: (datetime.time(1, 0), datetime.time(14, 0)),   # 星期六
            6: (datetime.time(1, 0), datetime.time(14, 0)),   # 星期日
        }

        start, end = restricted_times[weekday]

        # 判斷是否在禁止區段內（處理跨午夜的情況）
        in_restricted = False
        if start < end:
            # 時間區段沒有跨午夜
            in_restricted = start <= now_time < end
        else:
            # 時間區段跨午夜，例如 23:00 ~ 10:00
            in_restricted = now_time >= start or now_time < end

        if in_restricted:
            print(f"現在時間 {now_time} 在禁止區段 ({start}~{end})，跳過執行，時間：{now}")
            time.sleep(10.0)
        
            #滑動
            swipe_start = '500 1300'
            swipe_end = '500 500'
            swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
            time.sleep(2.0)

            if goflag == 0 :
                device.shell(f"am force-stop {package_name}")
                print("Shopee 已停止")
                time.sleep(2.0)
            
            goflag = 1
            nextsession = 0
            continue

        if goflag == 1 :
            # 啟動 Shopee
            start_command = f"am start -n {package_name}/{activity_name}"
            output = device.shell(start_command)
            print(f"Shopee 已啟動，輸出：\n{output}")
            time.sleep(4.0)
        
            tap(device, str((resolution_width / 2) + 50) + " " + str((resolution_height) - 200))
            #tap(device, "545 2180 ")
            time.sleep(2.0)
        goflag = 0

        # 如果不在禁止區段，就執行你的主程式
        print(f"現在時間 {now_time} 可以執行，時間：{now}")
    
        print(f"TotalCount：\n{str(TotalCount)}")
        if int(TotalCount) > int(LimitTotalCount):
            print(f"TotalCount 大於"+str(LimitTotalCount)+f"次：\n{str(TotalCount)}")
            time.sleep(100.0)
            continue

        result = judgment(0)
        if result == "wait":
            okflag = 0
            print("等待 不用處理")
        elif result == "next":
            okflag = 0
            print("下一筆")
            if nextflag > 5:
                nextflag = 0
                bounds = get_bounds_by_text(d, "直播短影音")
                if bounds:
                    click_bounds(d, bounds)
                    time.sleep(4.0)
            
                bounds = get_bounds_by_text(d, "直播")
                if bounds:
                    click_bounds(d, bounds)
                    time.sleep(4.0)
                    
                    swipe_start = '500 1300'
                    swipe_end = '500 100'
                    swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
                    time.sleep(6.0)
            
            swipe_start = '500 1300'
            swipe_end = '500 100'
            swipe_to_position(device, swipe_start, swipe_end)  # 确保屏幕滚动到固定位置
            time.sleep(6.0)
            
            if (resolution_height > 2000):
                jump = 200 + BaseJump
            else:
                jump = 150 + BaseJump
            Shopeecount = Shopeecount + 1
            ErrorCount = 0
            
            if d(resourceId="com.shopee.tw.dfpluginshopee7:id/ic_close").exists:
                #print("發現蝦皮關閉按鈕，正在點擊...")
                d(resourceId="com.shopee.tw.dfpluginshopee7:id/ic_close").click()
                #allspace =False
            if d(resourceId="com.shopee.tw.dfpluginshopee7:id/img_close").exists:
                #print("發現蝦皮關閉按鈕，正在點擊...")
                d(resourceId="com.shopee.tw.dfpluginshopee7:id/img_close").click()
                    
            nextflag = nextflag + 1
        elif result == "ok":
            if okflag == 1 :
                 # 關閉 Shopee
                device.shell(f"am force-stop {package_name}")
                print("Shopee 已停止")
                time.sleep(4.0)
                # 啟動 Shopee
                start_command = f"am start -n {package_name}/{activity_name}"
                output = device.shell(start_command)
                print(f"Shopee 已啟動，輸出：\n{output}")
                time.sleep(6.0)
        
                tap(device, str((resolution_width / 2) + 50) + " " + str((resolution_height) - 150))
                #tap(device, "545 2180 ")
                time.sleep(4.0)
                okflag = 0
                continue
            Shopeecount = 0
            if (resolution_height > 2000):
                jump = 200 + BaseJump
            else:
                jump = 150 + BaseJump
            ErrorCount = 0
            turn_on_screen()
            okflag = 1
            nextflag = 0
            continue
    
        print("重複")
    
        last_date = datetime.date.today()
    except Exception as ex:
        err_msg = str(ex)
        print(f"有重大錯誤: {err_msg}")

        if "not found" in err_msg:
            # 1. Define a unique event key so it tracks this specific error type
            event_key = f"{device_id}_not_found_error"
    
            # 2. Pass the event_key into both functions
            if not already_sent_today(event_key):
                try:
                    send_line_message(f"{device_id} 系統錯誤通知：{err_msg}")
                    mark_sent_today(event_key)  # Make sure to pass it here too if required
                    time.sleep(360.0)
                except Exception as line_ex:
                    print(f"LINE 發送失敗: {line_ex}")
            else:
                print("今天已經發過 LINE 訊息，不再重複發送。")