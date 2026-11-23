# -*- coding: utf-8 -*-
"""
Created on Sat Mar 27 12:23:27 2021

@author: dermo
"""
from ppadb.client import Client as AdbClient
import time
import pytesseract
from PIL import Image, ImageEnhance
import io
import os
import ddddocr
import subprocess
import cv2
import numpy as np
from paddleocr import PaddleOCR #paddlepaddle
import sys
import re
import uiautomator2 as u2

ocr = ddddocr.DdddOcr()
Pocr = PaddleOCR(use_angle_cls=False, lang='ch')  # lang='ch' 支援

 # 依據實際取出的 10 個點位 (比例, 目標 RGB)
SAMPLE_POINTS = [
   
]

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
    
def input_text(device, text):
    device.shell(f'input text {text}')
    
def swipe_to_position(device, start, end, duration=500):
    device.shell(f'input swipe {start} {end} {duration}')
    time.sleep(1)  # 等待滑动完成
    
def capture_screenshot(device):
    result = device.screencap()
    img = Image.open(io.BytesIO(result))


    # 轉換為灰階
    #gray_img = img.convert("L")

     # 保存到当前工作目录
    img.save(os.path.join(os.getcwd(), 'full_screen.png'))

    
    
    subprocess.run(["adb", "exec-out", "screencap", "-p", ">", "screen.png"], shell=True)


    return img

def crop_image(img, start_point, end_point):
    try:

        left, top = start_point
        right, bottom = end_point

        # 確保裁剪範圍在圖片範圍內
        img_width, img_height = img.size
        left = max(0, min(left, img_width))
        top = max(0, min(top, img_height))
        right = max(left, min(right, img_width))
        bottom = max(top, min(bottom, img_height))

        cropped_img = img.crop((left, top, right, bottom))
         # 保存到当前工作目录
        cropped_img.save(os.path.join(os.getcwd(), 'cropped_image.png'))
    except:
        cropped_img = None 
    return cropped_img

def ddddocr_image(img):
    try:
        image = Image.open(os.path.join(os.getcwd(), 'cropped_image.png'))
        result = ocr.classification(image)
    except:
        result = ""
    return result

def pytesseract_image(img):
   try:
       
        # 進行影像預處理
        img = img.convert("L")  # 轉為灰階，去除顏色雜訊

        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2)  # 提高對比度（數值可調整）

        # 進行 OCR 辨識，僅識別 `>` 等符號
        custom_config = r'-c tessedit_char_whitelist=">0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz" --psm 6'
        result = pytesseract.image_to_string(img, config=custom_config)

   except Exception as e:
        print(f"發生錯誤: {e}")
        result = ""

   return result.strip()  # 去除前後空白字元

def pytesseract_image_chi(img):
    try:
        # 影像預處理
        img = img.convert("L")  # 灰階
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2)

        # OCR（繁體中文）
        custom_config = r'--psm 6'
        result = pytesseract.image_to_string(
            img,
            lang='chi_tra',   # ⭐ 繁體中文
            config=custom_config
        )

    except Exception as e:
        print(f"發生錯誤: {e}")
        result = ""

    return result.strip()

def paddleocr_image(img_path):
    if img_path == None:
        return "" 
    full_path = os.path.join(os.getcwd(),  'cropped_image.png')
    results = Pocr.ocr(full_path, cls=True)
    # 組合所有辨識到的文字
    text = '\n'.join([ line[1][0] for block in results for line in block ])
    return text

def check_error_code(text, error_code):
    # 检查文本中是否包含指定的错误码
    if error_code in text:
        return True
    return False

def get_current_ime():
    try:
        result = subprocess.run(
            ["adb", "shell", "ime", "list", "-s"],
            stdout=subprocess.PIPE,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return None

def switch_to_english():
    target_ime = "com.google.android.inputmethod.latin/.LatinIME"
    current_ime = get_current_ime()

    if current_ime == target_ime:
        print("Input method is already set to English (US).")
    else:
        try:
            subprocess.run(["adb", "shell", "ime", "set", target_ime], check=True)
            print(f"Successfully switched to {target_ime}")
        except subprocess.CalledProcessError:
            print("Failed to switch input method.")

def adb_tap(device,x, y):
    """發送 ADB 點擊指令"""
    device.shell(f"input tap {x} {y}")

def count_text_elements(device_id, text_to_find, retries=3, delay=1):
    """
    計算畫面上符合指定文字的元素數量
    
    :param device_id: 裝置ID
    :param text_to_find: 要查找的文字
    :param retries: 找不到時重試次數
    :param delay: 每次重試間隔秒數
    :return: 數量 (int)
    """
    global d
    
    try:
        for attempt in range(1, retries + 1):
            elements = d.xpath(f'//*[@text="{text_to_find}"]').all()
            count = len(elements)

            if count > 0:
                return count
            else:
                if attempt < retries:
                    print(f"文字 '{text_to_find}' 未找到，等待 {delay} 秒後重試 ({attempt}/{retries})...")
                    time.sleep(delay)
                else:
                    print(f"文字 '{text_to_find}' 未找到，已達最大重試次數 ({retries})")
                    return 0

    except Exception as ex:
        return 0
def Key_Return():
    global d

    try:
        #subprocess.run(["adb", "-s", device_id, "shell", "input", "keyevent", "4"], check=True)
        d.press("back")
        print("Key_Return")
    except Exception as e:
        print(f"Key_Return 錯誤")

def extract_diagonal_sample_points(image_path, num_points=10):
    """
    載入原色圖，從左上到右下對角線取 10 個點的相對比例與 RGB 數值
    """
    img = image_path#Image.open(image_path).convert("RGB")
    w, h = img.size
    
    samples = []
    # 避免取在最外圍黑邊/邊框，在 10% ~ 90% 區間均勻取點
    for i in range(num_points):
        ratio = 0.10 + (0.80 * i / (num_points - 1))
        x = int(w * ratio)
        y = int(h * ratio)
        rgb = img.getpixel((x, y))
        samples.append({
            "ratio": round(ratio, 4),
            "rgb": rgb
        })
        print(f"點位 {i+1:2d} -> 相對比例: {ratio:.2f}, 像素坐標: ({x:3d}, {y:3d}), RGB: {rgb}")
        
    return samples

def is_original_button_colors(cropped_img, tolerance=40, min_match_count=7):
    """檢查裁剪後的圖片是否符合原色 (10 點中至少中 7 點)"""
    w, h = cropped_img.size
    matched_count = 0

    for ratio, target_rgb in SAMPLE_POINTS:
        x = min(int(w * ratio), w - 1)
        y = min(int(h * ratio), h - 1)
        actual_pixel = cropped_img.getpixel((x, y))
        actual_rgb = actual_pixel[:3]  # 忽略 Alpha 通道，只取 RGB

        diff = max(abs(a - t) for a, t in zip(actual_rgb, target_rgb))
        if diff <= tolerance:
            matched_count += 1

    return matched_count >= min_match_count

def solution_data_fun(cell):
    global start_row
    global start_col
    global start_x
    global start_y
    global step_x
    global step_y
    global num_start_x
    global num_y
    global num_step_x
    global d
    row, col, val = cell
        
    def should_fill(row, col):
        # 依 row/col 排序判斷是否已到起始格
        if row > start_row:
            return True
        if row < start_row:
            return False
        # row == start_row
        return col >= start_col

    # 只從指定起點開始做
    if not should_fill(row, col):
        return

    # 基本防呆
    if not (1 <= val <= 9):
        print(f"略過 [{row},{col}] val={val}（不在1~9）")
        return

    # 下方數字列座標 (1~9)
    if device_id == "R58N10RXWVF":
        start_point = (539, 286)  # 起始坐標 (x, y)
        end_point = (678, 332)    # 結束坐標 (x, y)
    else:
        start_point = (810, 458)  # 起始坐標 (x, y)
        end_point = (1046, 528)    # 結束坐標 (x, y)
        
    img = capture_screenshot(device)
    cropped_img = crop_image(img, start_point, end_point)
    resulttext = pytesseract_image_chi(cropped_img) 

    #extract_diagonal_sample_points(cropped_img)
   

    keywords = ["遊 戲 教 學", "游戳教享", "游戏教学", "游教學", "游戴教學", "游戳教學"]

    loop_count = 0  # 初始化計數器

    while True:
        # 1. 截圖並裁剪
        img = capture_screenshot(device)
        cropped_img = crop_image(img, start_point, end_point)

        # 2. 判斷是否為無遮罩原色
        if is_original_button_colors(cropped_img):
            # 原色正確才做 OCR，節省運算時間
            resulttext = paddleocr_image(cropped_img)
            print(f"原色相符，OCR 辨識結果: {resulttext}")

            # 3. 雙重條件滿足：顏色是原色 且 文字匹配成功
            if any(keyword in resulttext for keyword in keywords):
                print("✅ 成功辨識原色『遊戲教學』按鈕，退出等待。")
                break
        else:
            print("⏳ 畫面仍有遮罩或非目標畫面，繼續等待...")

        # --- 以下為尚未到達目標畫面時的操作 ---
        #find_element_by_text(device_id,"確認")
        
        Key_Return()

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

        loop_count += 1

        # 假設你使用的是 lxml 或類似的解析套件
        # 必須使用 .all() 來取得所有符合的元素
        for el in d.xpath('//*').all():
            # 1. 取得文字並過濾空白
            text = el.text.strip() if el.text else ""
    
            # 2. 取得這個 UI 節點的「所有屬性」(會回傳一個字典)
            # 裡面通常會包含 'class', 'resource-id', 'content-desc', 'package', 'bounds' 等重要資訊
            all_attribs = el.attrib 
    
            # 如果想過濾掉完全沒有內容的空節點，可以取消下面這兩行的註解
            # if not text and not all_attribs:
            #     continue

            print(f"📝 顯示文字: {text}")
            print(f"⚙️ 所有屬性: {all_attribs}")
            print("-" * 50)

        # 每跑 5 次點擊一次中間位置
        if loop_count >= 5:
            target_x = resolution_width / 2
            target_y = resolution_height / 2
            adb_tap(device, target_x, target_y)
            
            time.sleep(0.5)
            Key_Return()
            time.sleep(0.5)
            if device_id == "R58N10RXWVF":
                adb_tap(device,48, 103)
                time.sleep(0.5)
                adb_tap(device,652, 110)
                time.sleep(0.5)
            else:
                adb_tap(device,115, 205)
                time.sleep(0.5)
                adb_tap(device,142, 241)
                time.sleep(0.5)
            loop_count = 0
        time.sleep(3.5)  # 間隔重試

    # 等到條件成立後才會往下跑
    print("條件成立，繼續執行")
    # 1. 計算該格子的畫面座標
    target_x = int(start_x + (col - 1) * step_x)
    target_y = int(start_y + (row - 1) * step_y)
        
    # 2. 計算下方對應數字的座標
    val_x = int(num_start_x + (val - 1) * num_step_x)
        
    # 3. 執行點擊：先點位置，再點數字
    print(f"填寫 [{row}, {col}] 為 {val} -> 座標({target_x}, {target_y})")
    adb_tap(device,target_x, target_y)
    time.sleep(0.5) # 稍微延遲避免手機反應不及
    adb_tap(device,val_x, num_y)
    time.sleep(0.5)

def find_element_by_text(device_id, target_text):
    d = u2.connect(device_id)

    for el in d.xpath('//*').all():
        text = el.text
        bounds = el.attrib.get('bounds')
        if str(text).find(target_text) > -1:
            print("中了")
        if text and target_text in text:
            return el   # 找到就回傳元件

    return None  # 沒找到
def solve_sudoku():
    global start_row
    global start_col
    global start_x
    global start_y
    global step_x
    global step_y
    global num_start_x
    global num_y
    global num_step_x
    global d
    global SAMPLE_POINTS
     # --- 座標設定 ---
    # 棋盤起始與結束座標
    if device_id == "R58N10RXWVF":
        start_x, start_y = 60, 380
        end_x, end_y = 655, 970

        SAMPLE_POINTS = [
            (0.10, (72, 162, 255)),   # [藍] 左上角大面積藍底
            (0.19, (72, 162, 255)),   # [藍] 靠近文字前的藍底 (您驗證成功的點)
            (0.32, (255, 255, 255)),  # [白] 「遊/戲」左上方的粗筆畫
            (0.42, (255, 255, 255)),  # [白] 「戲」中間的粗筆畫
            (0.50, (72, 162, 255)),   # [藍] 正中間文字間的藍色空隙
            (0.62, (255, 255, 255)),  # [白] 「教」中間的粗筆畫
            (0.72, (255, 255, 255)),  # [白] 「學」中間的粗筆畫
            (0.81, (72, 162, 255)),   # [藍] 離開文字後的藍底 (您驗證成功的點)
            (0.88, (72, 162, 255)),   # [藍] 右下角大面積藍底
            (0.93, (72, 162, 255)),   # [藍] 右下角邊緣前的藍底
        ]
        # SAMPLE_POINTS = [
        #     (0.10, (85, 165, 255)),   # 1. 左上角藍色背景
        #     (0.19, (85, 165, 255)),   # 2. 接近文字的藍色背景
        #     (0.28, (255, 255, 255)),  # 3. 打中「遊」的白色筆畫
        #     (0.37, (255, 255, 255)),  # 4. 打中「戲」的白色筆畫
        #     (0.46, (255, 255, 255)),  # 5. 打中「戲」右下方的白色筆畫
        #     (0.54, (255, 255, 255)),  # 6. 打中「教」的白色筆畫
        #     (0.63, (85, 165, 255)),   # 7. 文字間的藍色空隙
        #     (0.72, (255, 255, 255)),  # 8. 打中「學」的白色筆畫
        #     (0.81, (85, 165, 255)),   # 9. 「學」字右下方離開文字的藍色背景
        #     (0.90, (230, 230, 230)),  # 10. 右下角的灰白色邊框/陰影
        # ]
        
    else:
        start_x, start_y = 95, 600
        end_x, end_y = 990, 1480
        
        SAMPLE_POINTS = [
            (0.10, (164, 200, 255)),
            (0.19, (72, 162, 255)),
            (0.28, (222, 239, 255)),
            (0.37, (255, 255, 255)),
            (0.46, (246, 250, 255)),
            (0.54, (245, 250, 255)),
            (0.63, (78, 161, 255)),
            (0.72, (255, 255, 255)),
            (0.81, (72, 162, 255)),
            (0.90, (209, 209, 209)),
        ]
        
    
    # 計算間距 (95到990分8個間隔, 600到1480分8個間隔)
    step_x = (end_x - start_x) / 8
    step_y = (end_y - start_y) / 8
    
    # 下方數字列座標 (1~9)
    if device_id == "R58N10RXWVF":
        num_start_x = 55
        num_y = 1355
        num_step_x = (663 - 55) / 8
    else:
        num_start_x = 80
        num_y = 2107
        num_step_x = (1007 - 80) / 8
    
   

    print("開始自動填入數獨...")

    for cell in solution_data:
        try:
            solution_data_fun(cell)
        except Exception as e:
            try:
                device, client = connect(deviceid)
                solution_data_fun(cell)
            except Exception as e:
                device, client = connect(deviceid)
                solution_data_fun(cell)

    print("填寫完成！")

if __name__ == '__main__':

  deviceid = ""
  #deviceid = "R58N10RXWVF"
  deviceid = "46081JEKB10015"
  #deviceid = "de824891"
  #deviceid = "FA75V1802306"
  device, client = connect(deviceid)
  device_id = device.serial
  #目前按鈕特性 是給 google pixel 8a用
  # 
  resolution, density, display_info = get_screen_info_from_device(device)

  print(f"解析度（wm size）：{resolution}")
  print(f"螢幕密度（wm density）：{density} dpi")
  if display_info:
    print(f"從 dumpsys display：{display_info['width']}x{display_info['height']}, {display_info['densityDpi']} dpi")
    
  d = u2.connect(device_id)

  start_row=1
  start_col=1
  start_x = 0
  start_y = 0
  step_x = 0
  step_y = 0
  num_start_x =0
  num_y=0
  num_step_x=0

  # 數獨解答資料 (僅填入空白格)
  solution_data = [
  [1, 2, 7], [1, 3, 8], [1, 4, 3], [1, 6, 4], [1, 8, 6],
  [2, 1, 4], [2, 2, 3], [2, 3, 9], [2, 5, 6], [2, 6, 8], [2, 7, 7], [2, 9, 2],
  [3, 1, 5], [3, 3, 1], [3, 4, 7], [3, 5, 9], [3, 6, 2], [3, 7, 8], [3, 8, 3], [3, 9, 4],
  [4, 1, 6], [4, 2, 2], [4, 3, 5], [4, 4, 1], [4, 5, 8], [4, 8, 7], [4, 9, 9],
  [5, 1, 1], [5, 2, 8], [5, 5, 7], [5, 6, 5], [5, 9, 3],
  [6, 2, 9], [6, 4, 4], [6, 6, 6], [6, 8, 8], [6, 9, 1],
  [7, 1, 8], [7, 3, 3], [7, 4, 2], [7, 5, 5], [7, 7, 1], [7, 8, 9], [7, 9, 6],
  [8, 1, 9], [8, 3, 6], [8, 4, 8], [8, 5, 3], [8, 6, 1], [8, 7, 2], [8, 8, 4],
  [9, 1, 7], [9, 2, 1], [9, 6, 9], [9, 7, 3], [9, 9, 8]
]





  solve_sudoku()

