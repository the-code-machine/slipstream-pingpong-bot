import json
import os
import subprocess
import time
from datetime import datetime, timezone, timedelta
import numpy as np
import MetaTrader5 as mt5
import config as cfg

IST = timezone(timedelta(hours=5, minutes=30))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CTRL_FILE = os.path.join(BASE_DIR, "bot_control.json")
STATUS_FILE = os.path.join(BASE_DIR, "bot_status.json")


def find_mt5_terminal():
    try:
        cmd = (
            'powershell -NoProfile -Command '
            '"Get-CimInstance Win32_Process -Filter \\"Name=\'terminal64.exe\'\\" '
            '| Select-Object -ExpandProperty ExecutablePath"'
        )
        out = subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL).strip().splitlines()
        for p in out:
            p = p.strip()
            if p and os.path.isfile(p):
                return p
    except Exception:
        pass

    for root in [r"C:\TradingBot", r"C:\Program Files", r"C:\Program Files (x86)", r"C:\Users"]:
        if not os.path.isdir(root):
            continue
        for dirpath, _, filenames in os.walk(root):
            if "terminal64.exe" in filenames:
                return os.path.join(dirpath, "terminal64.exe")
    return None


def scale_lot(cent_lot):
    raw = cent_lot * cfg.CENT_SCALE_FACTOR if getattr(cfg, "USE_CENT_EQUIV_SCALE", False) else cent_lot

    info = mt5.symbol_info(cfg.SYMBOL)
    step = info.volume_step if (info and info.volume_step > 0) else 0.01
    vmin = max(getattr(cfg, "MIN_BROKER_LOT", 0.01), info.volume_min if (info and info.volume_min > 0) else 0.01)
    vmax = info.volume_max if (info and info.volume_max > 0) else 100.0

    if raw < vmin:
        return round(vmin, 2)
    steps = max(1, round(raw / step))
    return round(min(vmax, steps * step), 2)


def get_tp_distance_usd(cnt):
    if cnt >= cfg.BE_BAILOUT_LVL:
        return 0.0
    if not getattr(cfg, "USE_CENT_EQUIV_SCALE", False):
        return cfg.BASE_TP_L1_L7_USD
    return round(cfg.BASE_TP_L1_L7_USD * cfg.CENT_SCALE_FACTOR, 4)


def connect_mt5():
    term_path = find_mt5_terminal()
    print(f"[MT5 PATH] {term_path}", flush=True)
    ok = (
        mt5.initialize(path=term_path, login=cfg.MT5_LOGIN, password=cfg.MT5_PASSWORD, server=cfg.MT5_SERVER)
        if term_path
        else mt5.initialize(login=cfg.MT5_LOGIN, password=cfg.MT5_PASSWORD, server=cfg.MT5_SERVER)
    )
    if not ok:
        raise RuntimeError(f"MT5 Login Failed: {mt5.last_error()} (path={term_path})")
    if not mt5.symbol_select(cfg.SYMBOL, True):
        raise RuntimeError(f"Symbol {cfg.SYMBOL} select failed!")
    acc = mt5.account_info()
    print(
        f"[CONNECTED] Login={acc.login} | Server={acc.server} | "
        f"Bal={acc.balance:.2f} {acc.currency} | Scale={'ON ('+str(cfg.CENT_SCALE_FACTOR)+')' if getattr(cfg, 'USE_CENT_EQUIV_SCALE', False) else 'OFF'}",
        flush=True,
    )


def get_positions():
    pos = mt5.positions_get(symbol=cfg.SYMBOL)
    if not pos:
        return []
    return [p for p in pos if p.magic == cfg.MAGIC]


def close_all():
    positions = get_positions()
    closed = 0
    tick = mt5.symbol_info_tick(cfg.SYMBOL)
    if not tick:
        return 0
    for p in positions:
        order_type = mt5.ORDER_TYPE_SELL if p.type == mt5.POSITION_TYPE_BUY else mt5.ORDER_TYPE_BUY
        price = tick.bid if p.type == mt5.POSITION_TYPE_BUY else tick.ask
        req = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": cfg.SYMBOL,
            "volume": p.volume,
            "type": order_type,
            "position": p.ticket,
            "price": price,
            "deviation": 50,
            "magic": cfg.MAGIC,
            "comment": cfg.COMMENT,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        res = mt5.order_send(req)
        if res and res.retcode == mt5.TRADE_RETCODE_DONE:
            closed += 1
    return closed


def open_order(direction, lot):
    tick = mt5.symbol_info_tick(cfg.SYMBOL)
    if not tick:
        return False
    order_type = mt5.ORDER_TYPE_BUY if direction == 1 else mt5.ORDER_TYPE_SELL
    price = tick.ask if direction == 1 else tick.bid
    req = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": cfg.SYMBOL,
        "volume": lot,
        "type": order_type,
        "price": price,
        "deviation": 50,
        "magic": cfg.MAGIC,
        "comment": cfg.COMMENT,
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }
    res = mt5.order_send(req)
    return res is not None and res.retcode == mt5.TRADE_RETCODE_DONE


def is_in_event_blackout(now_utc):
    for s_str, e_str in cfg.EVENT_BLACKOUT_UTC:
        s_dt = datetime.strptime(s_str, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        e_dt = datetime.strptime(e_str, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        if s_dt <= now_utc <= e_dt:
            return True
    return False


def is_volatility_spike():
    if not cfg.USE_SPIKE_FILTER:
        return False
    rates = mt5.copy_rates_from_pos(cfg.SYMBOL, mt5.TIMEFRAME_M15, 1, 15)
    if rates is None or len(rates) < 15:
        return False
    highs = np.array([r["high"] for r in rates])
    lows = np.array([r["low"] for r in rates])
    closes = np.array([r["close"] for r in rates])
    tr = np.maximum(
        highs[1:] - lows[1:],
        np.maximum(np.abs(highs[1:] - closes[:-1]), np.abs(lows[1:] - closes[:-1])),
    )
    atr = float(np.mean(tr))
    return (atr / closes[-1] * 100.0) > cfg.MAX_ATR_PRICE_PCT


def sync_remote_control(acc, positions):
    paused = bool(getattr(cfg, "BOT_PAUSED", False))
    force_close = bool(getattr(cfg, "FORCE_CLOSE_ALL", False))

    if os.path.exists(CTRL_FILE):
        try:
            with open(CTRL_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            paused = bool(data.get("paused", paused))
            force_close = bool(data.get("force_close_all", force_close))
        except Exception:
            pass

    floating = round(sum(p.profit for p in positions), 2) if positions else 0.0
    status = {
        "login": acc.login,
        "symbol": cfg.SYMBOL,
        "balance": round(acc.balance, 2),
        "equity": round(acc.equity, 2),
        "floating": floating,
        "pos_count": len(positions),
        "paused": paused,
        "force_close_all": force_close,
        "updated_at": int(time.time()),
    }
    try:
        tmp = STATUS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(status, f)
        os.replace(tmp, STATUS_FILE)
    except Exception:
        pass

    return paused, force_close


def main():
    connect_mt5()
    next_dir = 1
    last_add_ts = 0.0
    cooldown_until = 0.0
    peak_eq = mt5.account_info().equity

    while True:
        try:
            now_ts = time.time()
            now_utc = datetime.now(timezone.utc)
            now_ist = now_utc.astimezone(IST)
            tick = mt5.symbol_info_tick(cfg.SYMBOL)
            if not tick or tick.ask <= tick.bid:
                time.sleep(0.5)
                continue

            spread = tick.ask - tick.bid
            acc = mt5.account_info()
            if acc.equity > peak_eq:
                peak_eq = acc.equity
            dd_pct = ((peak_eq - acc.equity) / peak_eq * 100.0) if peak_eq > 0 else 0.0

            positions = get_positions()
            paused_now, force_close_now = sync_remote_control(acc, positions)

            if force_close_now:
                closed = close_all()
                print(f"[MANUAL] FORCE_CLOSE_ALL active. Closed={closed}", flush=True)
                time.sleep(3)
                continue

            cnt = len(positions)

            if cnt > 0:
                b_dir = 1 if positions[0].type == mt5.POSITION_TYPE_BUY else -1
                tot_vol = sum(p.volume for p in positions)
                w_avg = sum(p.price_open * p.volume for p in positions) / tot_vol
                last_p = max(positions, key=lambda p: p.time).price_open

                if cfg.EQ_CIRCUIT_BRKR_PCT > 0 and dd_pct >= cfg.EQ_CIRCUIT_BRKR_PCT:
                    close_all()
                    cooldown_until = now_ts + 4 * 3600
                    peak_eq = mt5.account_info().equity
                    next_dir = -b_dir
                    print(f"[CIRCUIT BREAKER] DD {dd_pct:.2f}% -> Closed all & paused 4h", flush=True)
                    continue

                target = get_tp_distance_usd(cnt)
                if (b_dir == 1 and tick.bid >= w_avg + target) or (b_dir == -1 and tick.ask <= w_avg - target):
                    if close_all() > 0:
                        next_dir = -b_dir
                        cooldown_until = now_ts + 1.0
                        print(f"[CLOSED] L{cnt} {'BUY' if b_dir==1 else 'SELL'} basket | Bal={mt5.account_info().balance:.2f}", flush=True)
                        continue

                if cnt < cfg.MAX_LEVELS and spread <= cfg.MAX_SPREAD_USD:
                    vel_ok = (cnt < cfg.VEL_BRAKE_LVL) or ((now_ts - last_add_ts) >= cfg.VEL_BRAKE_SEC)
                    if vel_ok:
                        need_add = (b_dir == 1 and tick.ask <= last_p - cfg.GRID_STEP_USD) or (
                            b_dir == -1 and tick.bid >= last_p + cfg.GRID_STEP_USD
                        )
                        if need_add:
                            mult = 1.0 if cnt == 1 else (2.0 ** (cnt - 1))
                            cent_lot = min(cfg.MAX_CENT_LOT, cfg.BASE_CENT_LOT * mult)
                            nxt_lot = scale_lot(cent_lot)
                            if open_order(b_dir, nxt_lot):
                                last_add_ts = now_ts
                                print(f"[ADD L{cnt+1}] {'BUY' if b_dir==1 else 'SELL'} {nxt_lot:.2f} (cent={cent_lot:.2f})", flush=True)
                time.sleep(0.25)
                continue

            if paused_now or now_ts < cooldown_until or spread > cfg.MAX_SPREAD_USD:
                time.sleep(1)
                continue
            if cfg.BLOCK_ROLLOVER_UTC and now_utc.hour == 0:
                time.sleep(5)
                continue
            if cfg.USE_SLEEP_SHIELD and (cfg.SLEEP_START_IST_HR <= now_ist.hour < cfg.SLEEP_END_IST_HR):
                time.sleep(10)
                continue
            if is_in_event_blackout(now_utc) or is_volatility_spike():
                time.sleep(10)
                continue

            l1_lot = scale_lot(cfg.BASE_CENT_LOT)
            if open_order(next_dir, l1_lot):
                last_add_ts = now_ts
                print(f"[OPEN L1] {'BUY' if next_dir==1 else 'SELL'} {l1_lot:.2f}", flush=True)

        except Exception as e:
            print("[ERROR]", e, flush=True)
            time.sleep(2)


if __name__ == "__main__":
    main()