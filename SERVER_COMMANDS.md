# freqtradev2 Server 啟動指令完整指南

## 🚀 快速開始

### 最簡單的方式（一鍵啟動）

```bash
# 進入項目目錄
cd /Users/lyj/Desktop/crypto_bot/freqtradev2

# 執行啟動腳本
bash START_SERVER.sh
```

然後選擇你想要的模式即可！

---

## 📋 所有啟動指令

### 1️⃣ **Dry Run 模式（推薦新手使用）**

```bash
freqtrade trade \
  --userdir user_data \
  --config user_data/config_backtest.json \
  --strategy DualTrackStrategy
```

**說明：**
- ✅ 完全模擬交易（不使用真實資金）
- ✅ 啟動 REST API 服務器
- ✅ 可以監控機器人狀態
- ⏰ 適合測試策略

**API 訪問：**
- 地址：`http://127.0.0.1:8080`
- 用戶名：`freqtrader`
- 密碼：`SuperSecurePassword`

---

### 2️⃣ **快速回測（5 分鐘內完成）**

```bash
freqtrade backtesting \
  --config user_data/config_backtest_quick.json \
  --userdir user_data \
  --strategy DualTrackStrategy \
  --timerange 20240101-20240331
```

**說明：**
- 只回測 Q1 2024（3 個月）
- 配置中 `max_open_trades: 3`（較少倉位）
- 速度快，適合快速驗證邏輯

**查看結果：**
```bash
freqtrade backtesting-show \
  --userdir user_data \
  --backtest-results user_data/backtest_results/
```

---

### 3️⃣ **完整年度回測（30 分鐘～2 小時）**

```bash
freqtrade backtesting \
  --config user_data/config_backtest.json \
  --userdir user_data \
  --strategy DualTrackStrategy \
  --timerange 20240101-20241231
```

**說明：**
- 回測整個 2024 年
- 配置中 `max_open_trades: 5`（更多倉位）
- 結果更準確，但耗時較長

**查看詳細統計：**
```bash
freqtrade backtesting-show \
  --userdir user_data \
  --backtest-results user_data/backtest_results/ \
  --min-date 2024-01-01
```

---

### 4️⃣ **實時交易模式（謹慎使用！）**

#### 先決條件：配置 API Key

編輯 `.env` 文件：
```env
# Binance (推薦用於市場數據)
BINANCE_API_KEY=your_actual_binance_key
BINANCE_API_SECRET=your_actual_binance_secret

# Pionex (用於實際交易)
PIONEX_API_KEY=your_actual_pionex_key
PIONEX_API_SECRET=your_actual_pionex_secret
```

#### 啟動命令

```bash
freqtrade trade \
  --userdir user_data \
  --config user_data/config_backtest.json \
  --strategy DualTrackStrategy
```

**⚠️ 風險警告：**
- 確保 `dry_run: false` 時才會實際交易
- 建議先用 Dry Run 模式測試
- 從小額開始，逐步增加

---

## 🔧 進階指令

### 下載歷史數據

```bash
# 下載 Binance 期貨數據（15m、4h、1d）
freqtrade download-data \
  --config user_data/config_backtest.json \
  --userdir user_data \
  --exchange binance \
  --pairs BTC/USDT ETH/USDT BNB/USDT SOL/USDT \
  --timeframe 15m 4h 1d \
  --timerange 20240101-20241231
```

**數據保存位置：** `user_data/data/binance/futures/`

---

### 生成回測圖表

```bash
# 生成 BTC/USDT 的詳細圖表
freqtrade plot-dataframe \
  --userdir user_data \
  --config user_data/config_backtest.json \
  --strategy DualTrackStrategy \
  --pairs BTC/USDT \
  --timerange 20240101-20240331 \
  --indicators ADX ATR
```

**輸出：** HTML 交互式圖表

---

### 查看策略配置

```bash
# 驗證策略是否正確加載
freqtrade show-config \
  --userdir user_data \
  --config user_data/config_backtest.json \
  --strategy DualTrackStrategy
```

---

### 列出可用策略

```bash
freqtrade list-strategies --userdir user_data
```

---

## 📊 配置文件說明

### `config_backtest.json` (完整年度回測)

```json
{
  "max_open_trades": 5,           // 同時最多 5 個倉位
  "stake_amount": 100,             // 每筆 100 USDT
  "timeframe": "15m",              // 主時間框架
  "dry_run": true,                 // 模擬模式
  "api_server": {
    "enabled": false,              // ⚠️ 回測時應該關閉
    "listen_port": 8080            // API 端口
  },
  "trading": {
    "mode": "futures",             // 期貨交易
    "margin_mode": "isolated",     // 逐倉保證金
    "leverage": 5                  // 5 倍槓桿
  }
}
```

### `config_backtest_quick.json` (快速測試)

```json
{
  "max_open_trades": 3,            // 快速測試，少倉位
  "stake_amount": 100,
  "pair_whitelist": [
    "BTC/USDT",                    // 只測 BTC 和 ETH
    "ETH/USDT"
  ]
}
```

---

## 🎯 常見使用場景

### 場景 1：開發階段（邊改代碼邊測試）

```bash
# 1. 快速回測驗證邏輯
freqtrade backtesting \
  --config user_data/config_backtest_quick.json \
  --userdir user_data \
  --strategy DualTrackStrategy \
  --timerange 20240101-20240331

# 2. 修改代碼後重新回測
# （重複 1）

# 3. 邏輯驗證無誤後
freqtrade trade \
  --userdir user_data \
  --config user_data/config_backtest.json \
  --strategy DualTrackStrategy  # Dry Run 模式測試
```

---

### 場景 2：性能驗證（驗證年度收益）

```bash
# 完整年度回測
freqtrade backtesting \
  --config user_data/config_backtest.json \
  --userdir user_data \
  --strategy DualTrackStrategy \
  --timerange 20240101-20241231

# 查看詳細報告
freqtrade backtesting-show \
  --userdir user_data \
  --backtest-results user_data/backtest_results/

# 導出為 CSV（方便分析）
freqtrade backtesting-show \
  --userdir user_data \
  --backtest-results user_data/backtest_results/ \
  --exportfilename results.csv
```

---

### 場景 3：實時監控（上線交易）

```bash
# 方式 A：後台運行（推薦）
nohup freqtrade trade \
  --userdir user_data \
  --config user_data/config_backtest.json \
  --strategy DualTrackStrategy > trading.log 2>&1 &

# 方式 B：使用 systemd（生產環境）
sudo systemctl start freqtrade

# 方式 C：使用 Docker（最安全）
docker-compose up -d
```

---

## 🐛 故障排除

### 問題 1：`freqtrade: command not found`

**解決：**
```bash
# 安裝依賴
pip install -e /Users/lyj/Desktop/crypto_bot/freqtradev2 --no-cache-dir

# 或者用絕對路徑執行
/Library/Frameworks/Python.framework/Versions/3.11/bin/freqtrade trade \
  --userdir user_data \
  --config user_data/config_backtest.json \
  --strategy DualTrackStrategy
```

---

### 問題 2：`ModuleNotFoundError: No module named 'freqtrade'`

**解決：**
```bash
cd /Users/lyj/Desktop/crypto_bot/freqtradev2
pip install -e . --no-cache-dir
freqtrade trade ...
```

---

### 問題 3：回測無訊號（沒有交易）

**檢查清單：**
1. 數據是否正確下載？
   ```bash
   ls -la user_data/data/binance/futures/
   ```

2. 策略是否正確加載？
   ```bash
   freqtrade show-config \
     --userdir user_data \
     --config user_data/config_backtest.json \
     --strategy DualTrackStrategy
   ```

3. ADX/ATR 計算是否有誤？
   - 檢查 `user_data/strategy/regime_filter.py`
   - 檢查 `user_data/indicators/adx_atr.py`

4. 進場閾值是否過於嚴格？
   - 檢查 `ADX_RANGING_THRESHOLD` (20)
   - 檢查 `ADX_TRENDING_THRESHOLD` (25)

---

### 問題 4：API Server 連不上

**檢查步驟：**
```bash
# 1. 確認端口是否被佔用
lsof -i :8080

# 2. 檢查防火牆
sudo lsof -i -P -n | grep LISTEN | grep 8080

# 3. 改用其他端口
# 編輯 config_backtest.json:
# "listen_port": 8081
```

---

## 📈 回測結果文件位置

回測完成後，結果文件保存在：

```
user_data/backtest_results/
├── backtest-result-2026-06-05_00-16-19.zip    (壓縮結果)
├── backtest-result-2026-06-05_00-16-19.meta.json  (元數據)
└── .last_result.json                           (最後一次結果摘要)
```

查看最後一次回測摘要：
```bash
cat user_data/backtest_results/.last_result.json
```

---

## 🔑 關鍵環境變數

如需使用真實 API，編輯 `.env`：

```env
# Binance (市場數據)
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret

# Pionex (交易執行)
PIONEX_API_KEY=your_key
PIONEX_API_SECRET=your_secret

# Discord 通知
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR_ID/YOUR_TOKEN

# 回測範圍
BACKTEST_START_DATE=2024-01-01
BACKTEST_END_DATE=2024-12-31

# 風控參數
BLACKSWAN_MULTIPLIER=3.0
SAFETY_ALPHA=0.005
MMR=0.004
```

---

## ✅ 檢查清單

啟動前確認：

- [ ] 在項目根目錄
- [ ] `.env` 文件已配置（或至少存在）
- [ ] `user_data/config_backtest.json` 存在
- [ ] `user_data/strategies/DualTrackStrategy.py` 存在
- [ ] Python 3.10+ 已安裝
- [ ] freqtrade 依賴已安裝

運行檢查：
```bash
freqtrade list-strategies --userdir user_data | grep DualTrackStrategy
```

---

## 🎓 推薦流程

```
1. 快速回測驗證邏輯（5 分鐘）
   ↓
2. 修復任何問題（如果有）
   ↓
3. Dry Run 模式測試（1-2 小時觀察）
   ↓
4. 完整年度回測驗證性能（等待 30 分鐘～2 小時）
   ↓
5. 查看回測報告，評估是否上線
   ↓
6. 如果性能滿意，配置真實 API 並上線
```

---

**有任何問題？**
- 查看 `/Users/lyj/Desktop/crypto_bot/freqtradev2/IMPLEMENTATION_SUMMARY.md` 了解功能
- 查看 `user_data/strategies/DualTrackStrategy.py` 了解策略細節
- 查看 Freqtrade 官方文檔：https://www.freqtrade.io
