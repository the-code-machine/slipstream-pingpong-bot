# === MT5 LOGIN ===
MT5_LOGIN    = 480822894
MT5_PASSWORD = "YOUR_TRADING_PASSWORD"
MT5_SERVER   = "Exness-MT5Trial11"
SYMBOL       = "XAUUSDm"
MAGIC        = 20261211
COMMENT      = "slipstream-gridbot"

# === CENT-EQUIVALENT SCALING ($1,000 USD = 100,000 CENTS) ===
# True = scale risk/lots/TP relative to reference $1,000 (100,000 cent units)
# When running on a $1,000 USD Standard account (100x bigger $ per lot than USC),
# CENT_SCALE_FACTOR = 0.01 scales monetary exposure down to cent-like % risk.
USE_CENT_EQUIV_SCALE = True
CENT_SCALE_FACTOR    = 0.01       # 0.01 for $1k USD account vs $1k (100k USC) cent account
MIN_BROKER_LOT       = 0.01       # MT5 standard minimum lot

# === CORE PING-PONG MARTINGALE (SLIPSTREAM) ===
BASE_CENT_LOT        = 0.01       # 1 cent-unit base lot -> scaled by CENT_SCALE_FACTOR
MAX_CENT_LOT         = 5.12       # 512 cent-unit cap   -> scaled by CENT_SCALE_FACTOR
MAX_LEVELS           = 13
GRID_STEP_USD        = 3.53       # Gold price grid step ($/oz)
BASE_TP_L1_L7_USD    = 1.80       # Reference TP distance ($/oz)
BE_BAILOUT_LVL       = 8          # L8+ breakeven bailout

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
EQ_CIRCUIT_BRKR_PCT  = 0.0