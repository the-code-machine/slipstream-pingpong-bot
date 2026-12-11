# === MT5 LOGIN ===
MT5_LOGIN    = 480822894
MT5_PASSWORD = "YOUR_TRADING_PASSWORD"
MT5_SERVER   = "Exness-MT5Trial11"
SYMBOL       = "XAUUSDm"
MAGIC        = 20261211
COMMENT      = "slipstream-gridbot"

# === CENT-EQUIVALENT SCALE (~100,000 BALANCE / $1,000 CENT EQUIVALENT) ===
# Account balance is ~99,574.13 (~100k cent-equivalent), so run 1:1 with
# BASE_LOT = 0.01, GRID_STEP_USD = 3.53, and TP_L1_L7_USD = 1.80.
USE_CENT_EQUIV_SCALE = False
CENT_SCALE_FACTOR    = 1.0
MIN_BROKER_LOT       = 0.01

# === CORE PING-PONG MARTINGALE (SLIPSTREAM) ===
BASE_CENT_LOT        = 0.01
MAX_CENT_LOT         = 5.12
MAX_LEVELS           = 8           # Safe cap during testing (max 13 in full strategy)
GRID_STEP_USD        = 3.53
BASE_TP_L1_L7_USD    = 1.80
BE_BAILOUT_LVL       = 8

# === HARDCODED MANUAL CONTROLS (Future Telegram Hooks) ===
BOT_PAUSED           = False
FORCE_CLOSE_ALL      = False

# === GUARDRAILS ===
USE_SLEEP_SHIELD     = True
SLEEP_START_IST_HR   = 1
SLEEP_END_IST_HR     = 7
BLOCK_ROLLOVER_UTC   = True

EVENT_BLACKOUT_UTC   = [
    ("2026-12-16 18:30", "2026-12-16 20:00"),
]

USE_SPIKE_FILTER     = True
MAX_ATR_PRICE_PCT    = 0.45
MAX_SPREAD_USD       = 0.60
VEL_BRAKE_LVL        = 5
VEL_BRAKE_SEC        = 180
EQ_CIRCUIT_BRKR_PCT  = 25.0        # Auto-close & 4h pause if equity DD hits 25%