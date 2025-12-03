import requests
import json
import pandas as pd

# --- API 資訊 ---
API_URL = "https://opendata.cwa.gov.tw/dataset/forecast/F-A0010-001"
API_KEY = "CWA-089BD464-7FD8-4B0B-A7C2-D8F8DE7C3C8F"
OUTPUT_FORMAT = "JSON"

# 完整的請求網址
request_url = f"{API_URL}?Authorization={API_KEY}&format={OUTPUT_FORMAT}"

def fetch_and_extract_temperature(url):
    """
    下載 CWA JSON 檔案並萃取所有地區的 MaxT 和 MinT 資訊。
    """
    print(f"正在向 CWA API 發送請求...")
    try:
        # 1. 執行 HTTP GET 請求
        response = requests.get(url)
        response.raise_for_status()  # 如果 HTTP 錯誤，拋出異常 (例如 401 授權失敗)
        
        data = response.json()
        print("資料下載成功，開始解析...")
        
        all_temperature_data = []

        # 2. 定位到天氣預報數據的核心路徑
        # 根據 F-A0010-001 的結構，路徑可能如下 (與您上次提供的範例相似)
        location_data = data \
                        ['cwaopendata'] \
                        ['resources'] \
                        ['resource'] \
                        ['data'] \
                        ['agrWeatherForecasts'] \
                        ['weatherForecasts'] \
                        ['location']
        
        # 3. 遍歷每個地區
        for location in location_data:
            location_name = location['locationName']
            weather_elements = location['weatherElements']
            
            # 確保 'MaxT' 和 'MinT' 存在
            if 'MaxT' in weather_elements and 'MinT' in weather_elements:
                max_t_daily = weather_elements['MaxT']['daily']
                min_t_daily = weather_elements['MinT']['daily']
                
                # 4. 遍歷每日預報，結合最高溫和最低溫
                for max_t_item, min_t_item in zip(max_t_daily, min_t_daily):
                    
                    # 進行基本的資料驗證
                    if max_t_item['dataDate'] != min_t_item['dataDate']:
                        print(f"警告：日期不匹配於 {location_name}，跳過此筆資料。")
                        continue

                    entry = {
                        '地區': location_name,
                        '日期': max_t_item['dataDate'],
                        '最高溫(MaxT)': max_t_item['temperature'],
                        '最低溫(MinT)': min_t_item['temperature']
                    }
                    all_temperature_data.append(entry)

        # 5. 將結果轉換為 DataFrame
        df = pd.DataFrame(all_temperature_data)
        
        # 轉換溫度欄位為數值型，並設定單位 (假設為攝氏度 °C)
        df['最高溫(MaxT)'] = pd.to_numeric(df['最高溫(MaxT)'], errors='coerce')
        df['最低溫(MinT)'] = pd.to_numeric(df['最低溫(MinT)'], errors='coerce')
        
        return df

    except requests.exceptions.RequestException as e:
        print(f"❌ 網路請求錯誤: {e}")
        print("請檢查您的 API 授權碼或網路連線。")
        return None
    except KeyError as e:
        print(f"❌ JSON 解析錯誤: 找不到預期的 key: {e}")
        print("API 資料結構可能已變動，請檢查最新的資料格式。")
        return None
    except Exception as e:
        print(f"❌ 發生未知錯誤: {e}")
        return None


# 執行函數並顯示結果
temperature_df = fetch_and_extract_temperature(request_url)

if temperature_df is not None:
    print("\n--- 成功擷取溫度資訊 (MaxT / MinT) ---")
    print(temperature_df)
    
    # 範例：將結果匯出成 CSV 檔案
    # temperature_df.to_csv("cwa_weekly_temperature.csv", index=False, encoding='utf-8-sig')
    # print("\n資料已匯出至 cwa_weekly_temperature.csv")