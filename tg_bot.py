import json
import os
import time
import requests

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "9109216948:AAFycCExtyCUGY37c9B42sfpZGsP8UocnxA")
ALLOWED_CHAT_ID = 1843663386 # Apna numeric chat_id yahan daalo

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CTRL_FILE = os.path.join(BASE_DIR, "bot_control.json")
STATUS_FILE = os.path.join(BASE_DIR, "bot_status.json")
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"


def load_control():
    if not os.path.exists(CTRL_FILE):
        return {"paused": False, "force_close_all": False}
    try:
        with open(CTRL_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"paused": False, "force_close_all": False}


def save_control(data):
    tmp = CTRL_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, CTRL_FILE)


def send_msg(chat_id, text):
    try:
        requests.post(f"{API_URL}/sendMessage", json={"chat_id": chat_id, "text": text}, timeout=10)
    except Exception as e:
        print("[TG SEND ERR]", e, flush=True)


def get_status_text():
    ctrl = load_control()
    if not os.path.exists(STATUS_FILE):
        return (
            f"Paused: {ctrl.get('paused')} | ForceClose: {ctrl.get('force_close_all')}\n"
            f"bot_status.json abhi nahi bana (check karo ki bot.py chal raha hai ya nahi)."
        )
    try:
        with open(STATUS_FILE, "r", encoding="utf-8") as f:
            st = json.load(f)
        age_sec = max(0, int(time.time() - st.get("updated_at", 0)))
        return (
            f"Login: {st.get('login')} ({st.get('symbol')})\n"
            f"Balance: {st.get('balance')} | Equity: {st.get('equity')}\n"
            f"Floating: {st.get('floating')} | Open Pos: {st.get('pos_count')}\n"
            f"Paused: {ctrl.get('paused')} | ForceClose: {ctrl.get('force_close_all')}\n"
            f"Last Update: {age_sec}s ago"
        )
    except Exception as e:
        return f"Status read error: {e}"


def main():
    if not BOT_TOKEN or "PASTE_YOUR_BOT_TOKEN_HERE" in BOT_TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN or BOT_TOKEN before running tg_bot.py")

    offset = None
    print("[TG BOT] Started polling...", flush=True)
    while True:
        try:
            params = {"timeout": 25}
            if offset is not None:
                params["offset"] = offset
            resp = requests.get(f"{API_URL}/getUpdates", params=params, timeout=35).json()
            for upd in resp.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or {}
                chat_id = (msg.get("chat") or {}).get("id")
                user_id = (msg.get("from") or {}).get("id")
                text = (msg.get("text") or "").strip().lower()
                if not text or chat_id is None:
                    continue

                if chat_id != ALLOWED_CHAT_ID or (user_id is not None and user_id != ALLOWED_CHAT_ID):
                    print(f"[TG BLOCKED] chat_id={chat_id} user_id={user_id}", flush=True)
                    send_msg(chat_id, "Unauthorized access.")
                    continue

                ctrl = load_control()
                if text in ("/status", "status"):
                    send_msg(chat_id, get_status_text())
                elif text in ("/pause", "pause"):
                    ctrl["paused"] = True
                    save_control(ctrl)
                    send_msg(chat_id, "PAUSED: Naye baskets band kar diye gaye hain.")
                elif text in ("/resume", "resume"):
                    ctrl["paused"] = False
                    ctrl["force_close_all"] = False
                    save_control(ctrl)
                    send_msg(chat_id, "RESUMED: Bot normal mode mein wapas aa gaya hai.")
                elif text in ("/closeall", "closeall"):
                    ctrl["force_close_all"] = True
                    save_control(ctrl)
                    send_msg(chat_id, "FORCE_CLOSE_ALL ON: Bot open positions close kar raha hai.")
                else:
                    send_msg(chat_id, "Available commands:\n/status\n/pause\n/resume\n/closeall")
        except Exception as e:
            print("[TG POLL ERR]", e, flush=True)
            time.sleep(3)


if __name__ == "__main__":
    main()