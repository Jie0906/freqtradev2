#!/bin/bash

# freqtradev2 Server 啟動腳本
# 說明：此腳本用於啟動 DualTrackStrategy 交易機器人 + Discord 實時監控

set -e

echo "════════════════════════════════════════════════════════"
echo "   freqtradev2 DualTrackStrategy Server 啟動"
echo "════════════════════════════════════════════════════════"
echo ""

# 獲取項目根目錄
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# 檢查是否在項目根目錄
if [ ! -f "user_data/config_backtest.json" ]; then
    echo "❌ 錯誤：請在項目根目錄運行此腳本"
    echo "   cd /Users/lyj/Desktop/crypto_bot/freqtradev2"
    exit 1
fi

# 檢查 .env 文件
if [ ! -f ".env" ]; then
    echo "⚠️  .env 文件不存在，正在建立預設配置..."
    cp .env.example .env 2>/dev/null || echo "DISCORD_TOKEN=未設置" > .env
fi

# 檢查 freqtrade 是否已安裝
if ! command -v freqtrade &> /dev/null; then
    echo "⚠️  freqtrade 未安裝，正在安裝依賴..."
    pip install -e . --no-cache-dir
    echo "✅ 安裝完成！"
fi

# 檢查 python-dotenv
if ! python3 -c "import dotenv" 2>/dev/null; then
    echo "⚠️  python-dotenv 未安裝，正在安裝..."
    pip install python-dotenv
fi

echo ""
echo "選擇啟動模式："
echo "════════════════════════════════════════════════════════"
echo "1) 【推薦】Dry Run 模式 + Discord 監控"
echo "2) 實時交易模式 + Discord 監控"
echo "3) 快速回測"
echo "4) 完整回測"
echo "5) 只啟動 Discord 實時監控（不啟動 Freqtrade）"
echo "6) 停止"
echo ""
read -p "請選擇 (1-6): " choice

# 啟動 Discord 監控的函數
start_discord_monitor() {
    echo ""
    echo "🟠 啟動 Discord 實時監控機器人..."

    # 檢查 Discord Token 是否已配置
    DISCORD_TOKEN=$(grep "^DISCORD_TOKEN=" .env | cut -d'=' -f2)
    if [ -z "$DISCORD_TOKEN" ] || [ "$DISCORD_TOKEN" = "未設置" ]; then
        echo "⚠️  警告：DISCORD_TOKEN 未設置，Discord 通知將被跳過"
        echo "   請編輯 .env 文件並填入 Discord Bot Token"
        return
    fi

    echo "   ✅ Discord Token 已設置"

    # 先發送測試訊息到市場數據頻道
    echo ""
    echo "📊 發送初始市場數據到 Discord..."
    python3 << 'PYTHON_EOF'
import os
import sys
from dotenv import load_dotenv

# 指定 .env 路徑
load_dotenv('.env')

token = os.getenv('DISCORD_TOKEN')
market_channel = os.getenv('DISCORD_MARKET_DATA_CHANNEL_ID')

if token and market_channel:
    from user_data.notify.discord_complete import send_market_summary

    # 獲取當前市場數據
    from freqtrade.exchange.public_api_client import BinancePublicAPI

    btc_ticker = BinancePublicAPI.get_ticker("BTCUSDT")
    eth_ticker = BinancePublicAPI.get_ticker("ETHUSDT")

    if btc_ticker and eth_ticker:
        market_data = {
            "btc_price": float(btc_ticker.get("lastPrice", 0)),
            "btc_change_24h": float(btc_ticker.get("priceChangePercent", 0)),
            "btc_dominance": 52.3,  # 示例數據
            "eth_price": float(eth_ticker.get("lastPrice", 0)),
            "eth_change_24h": float(eth_ticker.get("priceChangePercent", 0)),
            "eth_btc_rate": 0.02774,
            "total_market_cap_usd": 2450e9,
            "market_cap_change_24h_pct": 0.8,
            "total_volume_24h_usd": 89.5e9,
            "fear_greed_index": 62,
            "fear_greed_label": "貪婪"
        }

        send_market_summary(token, market_channel, market_data)
        print("   ✅ 市場數據已發送到 Discord")
    else:
        print("   ⚠️  無法獲取市場數據")
else:
    print("   ⚠️  Discord 配置不完整")
PYTHON_EOF

    # 發送財經消息範例
    echo ""
    echo "📰 發送財經消息範例到 Discord..."
    python3 << 'PYTHON_EOF'
import os
from dotenv import load_dotenv

# 指定 .env 路徑
load_dotenv('.env')

token = os.getenv('DISCORD_TOKEN')
warning_channel = os.getenv('DISCORD_RISK_WARNING_CHANNEL_ID')

if token and warning_channel:
    from user_data.notify.discord_complete import send_calendar_notification

    # 範例：重大經濟事件
    events = [
        {
            "date": "2026-06-05",
            "time": "21:00",
            "title": "美聯儲主席鮑威爾講話",
            "forecast": "N/A",
            "previous": "N/A"
        },
        {
            "date": "2026-06-06",
            "time": "14:30",
            "title": "美國非農就業人口 (NFP)",
            "forecast": "185K",
            "previous": "175K"
        }
    ]

    send_calendar_notification(token, warning_channel, events)
    print("   ✅ 財經消息已發送到 Discord")
else:
    print("   ⚠️  Discord 配置不完整")
PYTHON_EOF

    # 在後台啟動監控機器人
    echo ""
    echo "🤖 啟動實時監控機器人..."
    nohup python3 bot_realtime_monitor.py > logs/discord_monitor.log 2>&1 &
    MONITOR_PID=$!
    echo "   ✅ Discord 監控已啟動 (PID: $MONITOR_PID)"

    # 保存 PID 用於後續停止
    mkdir -p logs
    echo $MONITOR_PID > logs/discord_monitor.pid
}

# 停止 Discord 監控的函數
stop_discord_monitor() {
    if [ -f "logs/discord_monitor.pid" ]; then
        MONITOR_PID=$(cat logs/discord_monitor.pid)
        if kill -0 $MONITOR_PID 2>/dev/null; then
            kill $MONITOR_PID
            echo "✅ Discord 監控已停止"
        fi
        rm -f logs/discord_monitor.pid
    fi
}

# 建立 logs 目錄
mkdir -p logs

case $choice in
    1)
        echo ""
        echo "🚀 啟動 Dry Run 模式 + Discord 監控..."
        echo "   - 模擬交易（不使用真實資金）"
        echo "   - REST API: http://127.0.0.1:8080"
        echo "   - Discord 實時通知已啟用"
        echo ""

        # 先啟動 Discord 監控
        start_discord_monitor

        # 然後啟動 Freqtrade
        echo ""
        echo "🔵 啟動 Freqtrade 交易引擎..."
        freqtrade trade \
            --userdir user_data \
            --config user_data/config_backtest.json \
            --strategy DualTrackStrategy

        # Freqtrade 停止後，清理 Discord 監控
        stop_discord_monitor
        ;;
    2)
        echo ""
        echo "⚠️  實時交易模式需要配置真實 API Key"
        echo "   1. 編輯 .env 文件"
        echo "   2. 填入 BINANCE_API_KEY 和 BINANCE_API_SECRET"
        echo "   3. 或填入 PIONEX_API_KEY 和 PIONEX_API_SECRET"
        echo ""
        read -p "已配置 API Key? (y/n): " confirm
        if [ "$confirm" = "y" ]; then
            echo ""
            echo "🚀 啟動實時交易模式 + Discord 監控..."

            # 先啟動 Discord 監控
            start_discord_monitor

            # 然後啟動 Freqtrade
            echo ""
            echo "🔵 啟動 Freqtrade 交易引擎..."
            freqtrade trade \
                --userdir user_data \
                --config user_data/config_backtest.json \
                --strategy DualTrackStrategy

            # Freqtrade 停止後，清理 Discord 監控
            stop_discord_monitor
        else
            echo "❌ 請先配置 API Key"
            exit 1
        fi
        ;;
    3)
        echo ""
        echo "🧪 執行快速回測（Q1 2024）..."
        freqtrade backtesting \
            --config user_data/config_backtest_quick.json \
            --userdir user_data \
            --strategy DualTrackStrategy \
            --timerange 20240101-20240331 \
            --datadir user_data/data/binance/futures/
        echo ""
        echo "✅ 回測完成！查看結果："
        echo "   freqtrade backtesting-show --userdir user_data"
        ;;
    4)
        echo ""
        echo "🧪 執行完整年度回測（2024）..."
        freqtrade backtesting \
            --config user_data/config_backtest.json \
            --userdir user_data \
            --strategy DualTrackStrategy \
            --timerange 20240101-20241231 \
            --datadir user_data/data/binance/futures/
        echo ""
        echo "✅ 回測完成！查看結果："
        echo "   freqtrade backtesting-show --userdir user_data"
        ;;
    5)
        echo ""
        echo "🟠 只啟動 Discord 實時監控..."
        start_discord_monitor

        echo ""
        echo "💡 實時監控已啟動！"
        echo "   - 每 5 分鐘掃描一次市場"
        echo "   - 檢測 Module A/B 進場訊號"
        echo "   - 監測黑天鵝事件"
        echo ""
        echo "按 Ctrl+C 停止監控"

        # 等待用戶中斷
        trap stop_discord_monitor EXIT
        wait
        ;;
    6)
        echo "再見！"
        exit 0
        ;;
    *)
        echo "❌ 無效選擇"
        exit 1
        ;;
esac
