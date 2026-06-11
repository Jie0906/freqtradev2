"""
交易系統全局常數定義
用於 Module A/B 策略、風控計算、指標門檻
"""

# ════════ 手續費（派網標準）════════
TAKER_FEE = 0.0005      # Taker 手續費 0.05%
MAKER_FEE = 0.0002      # Maker 手續費 0.02%
ROUNDTRIP_FEE = 0.001   # 往返手續費 (Taker * 2)

# ════════ 保證金與風控 ════════
MMR = 0.004                 # 維持保證金率 0.4%（派網標準）
SAFETY_ALPHA = 0.005        # 安全緩衝因子 0.5%
RISK_PER_TRADE = 100        # 每筆交易風險額度 100 USD

# ════════ 指標門檻（ADX）════════
ADX_PERIOD = 14                         # ADX 週期
ADX_RANGING_THRESHOLD = 20              # 區間市判定（ADX < 20）
ADX_TRENDING_THRESHOLD = 25             # 趨勢市判定（ADX > 25）
ADX_BUFFER_ZONE = (20, 25)              # 緩衝盲區，保持前次狀態
ADX_PREWARNING_THRESHOLD = 30           # 變盤預警（4H ADX > 30）

# ════════ 指標門檻（ATR 與波幅）════════
ATR_PERIOD = 14                         # ATR 週期
ATR_BLACK_SWAN_MULTIPLIER = 3.0         # 黑天鵝波幅倍數（> 歷史平均的 3 倍）

# ════════ 時間框架相關 ════════
LOOKBACK_BARS_4H = 84              # 14 天 = 84 根 4H K線（Module B Snapshot）
LOOKBACK_BARS_VOLUME = 20          # 成交量均線 20 根
ENTRY_VOLUME_MULTIPLIER = 1.5      # 進場成交量倍數（Module A）
EXIT_VOLUME_THRESHOLD = 0.8        # 縮量止跌判定（< 平均的 80%，Module B）

# ════════ 持倉時限 ════════
MAX_HOLDING_HOURS = 336            # 最大持倉時限 336 小時（14 天）
MAX_HOLDING_CANDLES_4H = 84        # 對應 84 根 4H K線

# ════════ 網格策略（Module B）════════
GRID_PROFIT_MARGIN_MIN = 0.003     # 單格最小利潤 0.3%
GRID_PROFIT_MARGIN_MAX = 0.005     # 單格最大利潤 0.5%
GRID_MIN_COUNT = 20                # 最小格子數
GRID_MAX_COUNT = 100               # 最大格子數

# ════════ 共振評分權重（100 分滿分）════════
SCORE_VOLUME_WEIGHT = 0.4           # 量能爆發度 40%
SCORE_STRUCTURE_WEIGHT = 0.3        # 大週期結構共振 30%
SCORE_MOMENTUM_WEIGHT = 0.3         # 大盤順風度 30%

# ════════ API 相關常數 ════════
API_TIMEOUT_SECONDS = 10            # API 超時時間
API_RETRY_COUNT = 3                 # API 重試次數
API_RETRY_DELAY = 1.0               # API 重試延遲（秒）

# ════════ 選幣濾網常數 ════════
# A 組（傳統加密）
GROUP_A_MIN_24H_VOLUME = 50_000_000  # 24H 成交量 > 5000 萬 USDT
GROUP_A_MIN_CANDLE_AGE = 90          # 合約上線時間 > 90 天
GROUP_A_GRID_ATR_RANGE = (0.03, 0.07)  # 網格標的 ATR% 3~7%
GROUP_A_TREND_ATR_MIN = 0.05         # 趨勢標的 ATR% > 5%
GROUP_A_SPREAD_MAX = 0.001           # 買賣價差 < 0.1%

# B 組（美股代幣）
GROUP_B_MIN_24H_VOLUME = 10_000_000  # 24H 成交量 > 1000 萬 USDT
GROUP_B_FUNDING_RATE_RANGE = (-0.12, 0.12)  # 年化資金費率 ±12%
GROUP_B_AFTERHOURS_DIVERGENCE_MAX = 0.005  # 盤後背離 < 0.5%
GROUP_B_SPREAD_MAX = 0.001           # 買賣價差 < 0.1%

# ════════ 財報日相關 ════════
EARNINGS_BLACKOUT_DAYS = 3          # 財報日前 3 天強制移出名義池

# ════════ 時區常數（硬編碼）════════
# A 組（Crypto）
CRYPTO_1D_UTC_HOUR = 0              # 1D 日線切分點（UTC 00:00）
CRYPTO_1D_TAIWAN_HOUR = 8           # 對應台灣時間 08:00

# B 組（xStocks / 美股代幣）
# NYSE 交易時間：09:30~16:00 EDT/EST
# 夏令時（3月第二個週日 ~ 11月第一個週日）：UTC-4（EDT）
# 冬令時（其他）：UTC-5（EST）
XSTOCKS_NYSE_OPEN_HOUR_EDT = 9      # 夏令時開盤 09:30（UTC-4）
XSTOCKS_NYSE_CLOSE_HOUR_EDT = 16    # 夏令時收盤 16:00（UTC-4）
XSTOCKS_NYSE_OPEN_HOUR_EST = 9      # 冬令時開盤 09:30（UTC-5）
XSTOCKS_NYSE_CLOSE_HOUR_EST = 16    # 冬令時收盤 16:00（UTC-5）
XSTOCKS_1D_TAIWAN_HOUR_EDT = 4      # 1D 結算點（台灣時間次日 04:00，夏令時）
XSTOCKS_1D_TAIWAN_HOUR_EST = 5      # 1D 結算點（台灣時間次日 05:00，冬令時）

# ════════ 交易方向常數 ════════
DIRECTION_LONG = "LONG"
DIRECTION_SHORT = "SHORT"
DIRECTION_NEUTRAL = "NEUTRAL"

# ════════ 市場狀態常數 ════════
REGIME_RANGING = "ranging"          # 區間震盪市（1D ADX < 20）
REGIME_TRENDING = "trending"        # 單邊趨勢市（1D ADX > 25）
REGIME_PREWARNING = "prewarning"    # 變盤預警（在 RANGING 中，4H ADX > 30 且斜率 > 0）
REGIME_FROZEN = "frozen"            # 黑天鵝冷凍（15M 波幅 > 歷史平均 3 倍）

# ════════ 訊號優先級常數 ════════
PRIORITY_LEVEL_1 = "level_1"        # 止損平倉（無條件通行）
PRIORITY_LEVEL_2 = "level_2"        # 異常冷凍狀態（阻止新訊號）
PRIORITY_LEVEL_3 = "level_3"        # 新開倉通知（冷凍期內封鎖）
