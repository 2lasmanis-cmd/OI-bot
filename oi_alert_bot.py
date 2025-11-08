import requests
import time
import schedule
from telegram import Bot

# === CONFIGURATION ===
TELEGRAM_TOKEN = "8541172605:AAEV9iSw5uluzUmHGQtRwhB9Po2BgUNnSuo"
CHAT_ID = "282984568"
MARKET_CAP_LIMIT = 100_000_000   # 100 million USD
OI_ALERT_RATIO = 0.1            # threshold
bot = Bot(token=TELEGRAM_TOKEN)


def get_market_data():
    """Fetch coins and market caps from CoinGecko"""
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {"vs_currency": "usd", "per_page": 250, "page": 1}
    data = requests.get(url, params=params).json()
    coins = {}
    for coin in data:
        if coin["market_cap"] and coin["market_cap"] < MARKET_CAP_LIMIT:
            coins[coin["symbol"].upper()] = {
                "name": coin["name"],
                "market_cap": coin["market_cap"]
            }
    return coins


def get_all_bybit_oi():
    """Get Open Interest for ALL Bybit USDT futures"""
    # Step 1: get all linear symbols
    url_info = "https://api.bybit.com/v5/market/instruments-info"
    resp = requests.get(url_info, params={"category": "linear"}, timeout=10).json()
    symbols = [i["symbol"] for i in resp["result"]["list"] if i["symbol"].endswith("USDT")]
    print(f"Found {len(symbols)} markets...")

    # Step 2: fetch OI
    oi_data = {}
    for sym in symbols:
        try:
            url_oi = "https://api.bybit.com/v5/market/open-interest"
            r = requests.get(url_oi, params={"category": "linear", "symbol": sym}, timeout=5).json()
            data = r.get("result", {}).get("list", [])
            if data:
                oi_value = float(data[0]["openInterestUsd"])
                oi_data[sym.replace("USDT", "")] = oi_value
            time.sleep(0.1)
        except Exception as e:
            print("Error:", e)
    return oi_data


def check_oi_ratio():
    mc_data = get_market_data()
    oi_data = get_all_bybit_oi()

    alerts = []
    for symbol, coin in mc_data.items():
        if symbol in oi_data:
            oi = oi_data[symbol]
            mc = coin["market_cap"]
            ratio = oi / mc if mc else 0
            if ratio > OI_ALERT_RATIO:
                alerts.append((symbol, ratio, mc, oi))

    if alerts:
        msg = "🚀 High OI/Mcap (Bybit)\n"
        for sym, ratio, mc, oi in alerts:
            msg += f"\n{sym}: {ratio:.2f} | MC=${mc/1e6:.1f}M | OI=${oi/1e6:.1f}M"
        bot.send_message(chat_id=CHAT_ID, text=msg, parse_mode="Markdown")
    else:
        print("No high OI coins found.")


def job():
    print("🔄 Checking Bybit OI ratios...")
    check_oi_ratio()


schedule.every(5).minutes.do(job)
print("✅ OI Alert Bot started (Bybit ALL pairs, 5min)...")
job()  # run immediately

while True:
    schedule.run_pending()
    time.sleep(5)