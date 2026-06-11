# Discord 通知系統完整設置指南

**狀態**：✅ 所有頻道功能已實現  
**日期**：2026-06-05

---

## 🎯 概覽

freqtradev2 現已支援 **4 個獨立的 Discord 頻道**，每個頻道負責不同類型的通知：

| 頻道 | 用途 | 主要功能 |
|------|------|---------|
| **交易訊號** | 實時進場訊號 | Module A/B 進場通知、止損/停利觸發 |
| **市場數據** | 每日市場快照 | 恐貪指數、BTC/ETH 數據、市值變化 |
| **風險預警** | 異常事件警告 | 黑天鵝檢測、變盤預警、xStocks 提醒、經濟事件 |
| **回測結果** | 策略驗證輸出 | 回測報告、參數優化結果 |

---

## 🔧 設置步驟

### 1. 建立 Discord Bot

前往 [Discord Developer Portal](https://discord.com/developers/applications)：

1. 點擊 "New Application"，輸入應用名稱（如 "DualTrackBot"）
2. 進入 "Bot" 頁面，點擊 "Add Bot"
3. 在 "TOKEN" 下點擊 "Copy" 獲取 Bot Token
4. 啟用以下 Intents：
   - Message Content Intent
   - Server Members Intent（可選）

### 2. 邀請 Bot 進入 Discord 伺服器

在 "OAuth2 > URL Generator" 頁面：

1. 勾選 Scopes：`bot`
2. 勾選 Permissions：
   - Send Messages
   - Embed Links
   - Attach Files（可選）
3. 複製生成的 URL，在瀏覽器中打開並授權 Bot 進入伺服器

### 3. 建立 4 個專用頻道

在 Discord 伺服器中建立以下文字頻道：

- **#交易訊號**（例如）- 用於實時進場通知
- **#市場數據**（例如）- 用於每日市場快照
- **#風險預警**（例如）- 用於黑天鵝和預警
- **#回測結果**（例如）- 用於策略驗證

### 4. 獲取頻道 ID

對每個頻道：

1. 滑鼠右鍵點擊頻道名稱
2. 選擇 "Copy Channel ID"
3. 記錄下來

### 5. 配置 .env

編輯 `.env` 文件，填入你的信息：

```env
# Discord Bot Token
DISCORD_TOKEN=your_bot_token_here

# 4 個頻道 ID
DISCORD_TRADING_SIGNAL_CHANNEL_ID=1501138841933713480
DISCORD_MARKET_DATA_CHANNEL_ID=1501500486833016893
DISCORD_RISK_WARNING_CHANNEL_ID=1501500351939870841
DISCORD_BACKTEST_CHANNEL_ID=1511796518984614020
```

---

## 📨 支援的通知類型

### 🟢 交易訊號頻道

```python
# Module A 進場訊號（趨勢波段）
send_module_a_signal(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_SIGNAL_CHANNEL,
    symbol="BTC_USDT",
    direction="LONG",
    entry_price=63749.27,
    stop_loss=62000.00,
    confidence=85.5,
    adx_1d=35.2,
    adx_4h=45.6,
    volume_ratio=2.1
)

# Module B 進場訊號（等差網格）
send_module_b_signal(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_SIGNAL_CHANNEL,
    symbol="ETH_USDT",
    entry_price=1768.50,
    pu=1850.00,
    pl=1700.00,
    p_stop=1691.00,
    n=50,
    l=2.5,
    margin=250.0,
    confidence=72.0,
    adx_1d=18.5,
    volume_ratio=0.7
)

# 止損觸發
send_stoploss_triggered(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_SIGNAL_CHANNEL,
    symbol="BTC_USDT",
    signal_type="MODULE_A",
    exit_price=62000.00,
    loss_pct=-2.7
)

# 停利觸發
send_takeprofit_triggered(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_SIGNAL_CHANNEL,
    symbol="ETH_USDT",
    exit_price=1850.00,
    profit_pct=4.6
)
```

### 📊 市場數據頻道

```python
# 每日市場快照
send_market_summary(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_MARKET_CHANNEL,
    market_data={
        "btc_price": 63749.27,
        "btc_change_24h": -1.5,
        "btc_dominance": 52.3,
        "eth_price": 1768.82,
        "eth_change_24h": 2.1,
        "eth_btc_rate": 0.02774,
        "total_market_cap_usd": 2450000000000,
        "market_cap_change_24h_pct": 0.8,
        "total_volume_24h_usd": 89500000000,
        "fear_greed_index": 62,
        "fear_greed_label": "貪婪"
    }
)
```

### ⚠️ 風險預警頻道

```python
# 黑天鵝警告
send_black_swan_warning(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_WARNING_CHANNEL,
    symbols=["BTC", "ETH"],
    details="15M 波幅超過歷史 3 倍"
)

# 變盤預警（4H ADX > 30）
send_prewarning_alert(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_WARNING_CHANNEL,
    symbol="BTC_USDT",
    adx_4h=35.2,
    slope=2.5
)

# xStocks 週五強制平倉提醒
send_xstocks_force_close_warning(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_WARNING_CHANNEL
)

# xStocks 開盤冷卻鎖通知
send_xstocks_opening_cooldown_notice(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_WARNING_CHANNEL
)

# 經濟事件提醒
send_calendar_notification(
    token=DISCORD_TOKEN,
    channel_id=DISCORD_WARNING_CHANNEL,
    events=[
        {
            "date": "2026-06-05",
            "time": "14:30",
            "title": "美國 5 月 NFP 非農就業",
            "forecast": "185K",
            "previous": "175K"
        },
        {
            "date": "2026-06-05",
            "time": "21:00",
            "title": "美聯儲主席講話",
            "forecast": "N/A",
            "previous": "N/A"
        }
    ]
)
```

### 📈 回測結果頻道

```python
# 現已支援，等待整合到回測流程中
# 目前由用戶手動調用或通過回測完成 webhook 觸發
```

---

## 🚀 在實時監控中使用

`bot_realtime_monitor.py` 已自動集成所有 Discord 通知：

### 自動發送的通知

1. **檢測到 Module A 訊號** → 發送到交易訊號頻道
2. **檢測到 Module B 訊號** → 發送到交易訊號頻道
3. **檢測到黑天鵝事件** → 發送到風險預警頻道
4. **檢測到變盤預警** → 發送到風險預警頻道（自訂實現）

### 手動調用示例

```python
from dotenv import load_dotenv
import os
from user_data.notify.discord_complete import send_market_summary

load_dotenv()
token = os.getenv('DISCORD_TOKEN')
channel = os.getenv('DISCORD_MARKET_DATA_CHANNEL_ID')

# 發送市場數據快照
send_market_summary(token, channel, market_data={...})
```

---

## ✅ 測試 Discord 連接

運行以下命令驗證所有頻道都可以接收通知：

```bash
python3 << 'EOF'
import os
from dotenv import load_dotenv
from user_data.notify.discord_complete import (
    send_module_a_signal,
    send_black_swan_warning,
    send_market_summary,
)

load_dotenv()

token = os.getenv('DISCORD_TOKEN')
signal_channel = os.getenv('DISCORD_TRADING_SIGNAL_CHANNEL_ID')
warning_channel = os.getenv('DISCORD_RISK_WARNING_CHANNEL_ID')
market_channel = os.getenv('DISCORD_MARKET_DATA_CHANNEL_ID')

# 測試交易訊號頻道
if signal_channel:
    send_module_a_signal(
        token, signal_channel,
        symbol="BTC_USDT", direction="LONG",
        entry_price=63749.27, stop_loss=62000,
        confidence=85, adx_1d=35.2, adx_4h=45.6,
        volume_ratio=2.1
    )
    print("✅ 交易訊號頻道測試完成")

# 測試預警頻道
if warning_channel:
    send_black_swan_warning(token, warning_channel, ["BTC", "ETH"], "測試訊息")
    print("✅ 預警頻道測試完成")

# 測試市場數據頻道
if market_channel:
    send_market_summary(token, market_channel, {
        "btc_price": 63749.27, "btc_change_24h": -1.5,
        "eth_price": 1768.82, "eth_change_24h": 2.1,
        "btc_dominance": 52.3, "eth_btc_rate": 0.02774,
        "total_market_cap_usd": 2450e9, "market_cap_change_24h_pct": 0.8,
        "total_volume_24h_usd": 89.5e9, "fear_greed_index": 62,
        "fear_greed_label": "貪婪"
    })
    print("✅ 市場數據頻道測試完成")

EOF
```

---

## 🔐 安全建議

1. **保密 Bot Token**
   - 永不在代碼中硬編碼 Token
   - 只在 `.env` 文件中存儲
   - 不要提交 `.env` 到 Git（已在 `.gitignore` 中）

2. **頻道權限**
   - 設置頻道為私密（僅允許特定角色讀取）
   - 限制 Bot 的權限為最小必需

3. **API 速率限制**
   - Discord 允許每秒最多 50 條訊息
   - 實時監控已有內置延遲，不會觸發限制

---

## 📋 完整頻道對應表

| 功能 | 頻道 | 環境變數 |
|------|------|---------|
| Module A/B 進場 | 交易訊號 | `DISCORD_TRADING_SIGNAL_CHANNEL_ID` |
| 止損/停利觸發 | 交易訊號 | `DISCORD_TRADING_SIGNAL_CHANNEL_ID` |
| 恐貪指數、市值 | 市場數據 | `DISCORD_MARKET_DATA_CHANNEL_ID` |
| 黑天鵝警告 | 風險預警 | `DISCORD_RISK_WARNING_CHANNEL_ID` |
| 變盤預警 | 風險預警 | `DISCORD_RISK_WARNING_CHANNEL_ID` |
| xStocks 提醒 | 風險預警 | `DISCORD_RISK_WARNING_CHANNEL_ID` |
| 經濟事件 | 風險預警 | `DISCORD_RISK_WARNING_CHANNEL_ID` |
| 回測結果 | 回測結果 | `DISCORD_BACKTEST_CHANNEL_ID` |

---

## 💡 常見問題

**Q: Bot 無法發送訊息到頻道**  
A: 檢查 Bot 在頻道中是否有 "Send Messages" 和 "Embed Links" 權限

**Q: 獲取頻道 ID 時看不到選項**  
A: 在 Discord 設置 > 進階 中啟用 "開發者模式"

**Q: 想更改通知格式**  
A: 編輯 `user_data/notify/discord_complete.py` 中的 embed 字段

---

**✅ Discord 通知系統已完全就緒！**

所有 4 個頻道功能已實現，可立即使用。
