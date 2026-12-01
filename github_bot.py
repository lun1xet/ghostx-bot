# -*- coding: utf-8 -*-
"""Одноразовый проход: проверяет FunPay и подтверждает заказы на сайте.
Запускается GitHub Actions каждые 5 минут."""
import os
import json
import hmac
import hashlib
import requests

GOLDEN_KEY = os.environ.get("GOLDEN_KEY", "")
USER_AGENT = os.environ.get("USER_AGENT", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
SITE_URL = os.environ.get("SITE_URL", "https://ghostx-store-production.up.railway.app")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "")

if not GOLDEN_KEY:
    print("GOLDEN_KEY not set")
    raise SystemExit(0)

try:
    from FunPayAPI import Account
except ImportError:
    print("FunPayAPI not installed")
    raise SystemExit(1)

account = Account(golden_key=GOLDEN_KEY, user_agent=USER_AGENT)
account.get()

def send_webhook(fp_number):
    payload = {"status": "paid", "funpay_order": fp_number}
    raw = json.dumps(payload).encode("utf-8")
    sig = hmac.new(WEBHOOK_SECRET.encode("utf-8"), raw, hashlib.sha256).hexdigest()
    r = requests.post(
        SITE_URL.rstrip("/") + "/api/webhook/funpay",
        data=raw,
        headers={"Content-Type": "application/json", "X-FunPay-Signature": sig},
        timeout=20,
    )
    print(f"[webhook] {fp_number} -> {r.status_code} {r.text}")

sales = account.get_sales() if hasattr(account, "get_sales") else []
count = 0
for order in sales or []:
    status = str(getattr(order, "status", "")).lower()
    if status not in ("closed", "paid", "completed", "done"):
        continue
    fp_number = "#" + str(getattr(order, "id", getattr(order, "order_id", "")))
    send_webhook(fp_number)
    count += 1

print(f"done: {count} orders processed")
