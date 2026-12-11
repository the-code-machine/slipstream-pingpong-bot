# === MT5 LOGIN (Terminal/Code se direct login — GUI ki zaroorat nahi) ===
MT5_LOGIN    = 480822894
MT5_PASSWORD = "YOUR_TRADING_PASSWORD"   # Yahan apna password daal dena
MT5_SERVER   = "Exness-MT5Trial11"
SYMBOL       = "XAUUSDm"                 # Exness Standard Demo Gold symbol
MAGIC        = 20261211
COMMENT      = "slipstream-gridbot"

# === CORE PING-PONG MARTINGALE (EXACT SLIPSTREAM) ===
BASE_LOT         = 0.01
MAX_SINGLE_LOT   = 5.12                  # L11+ cap (5.12, 5.12, 5.12)
MAX_LEVELS       = 13                    # Max L13 (safe test ke liye 10-11 kar sakte ho)
GRID_STEP_USD    = 3.53                  # Fixed $3.53 step
TP_L1_L7_USD     = 1.80                  # L1-L7 weighted avg +/- $1.80 TP
BE_BAILOUT_LVL   = 8                     # L8+ instant breakeven ($0.00) bailout

# === HARDCODED MANUAL CONTROLS (Baad mein Telegram se toggle honge) ===
BOT_PAUSED       = False                 # True = naye baskets band, open chalta rahega
FORCE_CLOSE_ALL  = False                 # True = sab close karke pause

# === GUARDRAILS (NEWS / EVENT + IST SLEEP + FLASH-CRASH BRAKE) ===
USE_SLEEP_SHIELD   = True                # 01:00 - 07:00 AM IST naye baskets band
SLEEP_START_IST_HR = 1
SLEEP_END_IST_HR   = 7
BLOCK_ROLLOVER_UTC = True                # 00:00 - 01:00 UTC band

# Hardcoded High-Impact Event Windows (UTC format: "YYYY-MM-DD HH:MM")
EVENT_BLACKOUT_UTC = [
    ("2026-12-16 18:30", "2026-12-16 20:00"),  # Example FOMC
]

USE_SPIKE_FILTER   = True
MAX_ATR_PRICE_PCT  = 0.45                # M15 ATR / Price > 0.45% par pause
MAX_SPREAD_USD     = 0.60
VEL_BRAKE_LVL      = 5                   # L5+ par har order ke beech min gap
VEL_BRAKE_SEC      = 180                 # 180 sec (3 min) velocity brake
EQ_CIRCUIT_BRKR_PCT = 0.0                # 0.0 = Off | 25.0 = 25% emergency equity SL