# 🚀 快速啟動指令（複製即可使用）

## 方案 1：互動式啟動（推薦新手）

```bash
cd /Users/lyj/Desktop/crypto_bot/freqtradev2
bash START_SERVER.sh
```

然後選擇你想要的模式！

---

## 方案 2：直接執行指令

### ✅ **最推薦：Dry Run 模式（模擬交易 + API 監控）**

```bash
cd /Users/lyj/Desktop/crypto_bot/freqtradev2
freqtrade trade --userdir user_data --config user_data/config_backtest.json --strategy DualTrackStrategy
```

完成後訪問：**http://127.0.0.1:8080**
- 用戶名：`freqtrader`
- 密碼：`SuperSecurePassword`

---

### 🧪 **快速回測（Q1 2024，5 分鐘內完成）**

```bash
cd /Users/lyj/Desktop/crypto_bot/freqtradev2
freqtrade backtesting --config user_data/config_backtest_quick.json --userdir user_data --strategy DualTrackStrategy --timerange 20240101-20240331
```

---

### 📊 **完整回測（整個 2024 年）**

```bash
cd /Users/lyj/Desktop/crypto_bot/freqtradev2
freqtrade backtesting --config user_data/config_backtest.json --userdir user_data --strategy DualTrackStrategy --timerange 20240101-20241231
```

---

### 查看回測結果

```bash
freqtrade backtesting-show --userdir user_data --backtest-results user_data/backtest_results/
```

---

## 常見問題

**Q: 提示 `freqtrade: command not found`？**

A: 安裝依賴
```bash
cd /Users/lyj/Desktop/crypto_bot/freqtradev2
pip install -e . --no-cache-dir
```

**Q: 提示 `ModuleNotFoundError`？**

A: 確保在項目根目錄
```bash
cd /Users/lyj/Desktop/crypto_bot/freqtradev2
```

**Q: 如何停止 Server？**

A: 按 `Ctrl+C`

---

## 下一步

- 📖 詳細指令：查看 `SERVER_COMMANDS.md`
- 🔧 設置 API：編輯 `.env` 文件
- 📊 查看代碼：編輯 `user_data/strategies/DualTrackStrategy.py`
