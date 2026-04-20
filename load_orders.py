import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()

RETAILCRM_URL = os.getenv("RETAILCRM_URL", "")
RETAILCRM_API_KEY = os.getenv("RETAILCRM_API_KEY", "")
API_URL = f"{RETAILCRM_URL}/api/v5/orders/create"

def load_orders():
    if not RETAILCRM_API_KEY:
        print("Ошибка: API ключ не найден")
        return

    with open("mock_orders.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    
    orders = data.get("orders", data) if isinstance(data, dict) else data
    print(f"Найдено заказов: {len(orders)}")

    success = 0
    failed = 0

    for i, order in enumerate(orders, 1):
        try:
            # 🔥 КЛЮЧЕВОЙ МОМЕНТ: order как JSON-строка
            post_data = {
                "apiKey": RETAILCRM_API_KEY,
                "order": json.dumps(order, ensure_ascii=False)  # Сериализуем весь заказ
            }

            response = requests.post(
                API_URL,
                data=post_data,  # form-urlencoded
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=30
            )

            if response.status_code in [200, 201]:
                success += 1
                customer_name = order.get('customer', {}).get('name', 'Unknown')
                result = response.json()
                print(f"[{i}/{len(orders)}] ✅ OK - {customer_name} (ID: {result.get('id', 'N/A')})")
            else:
                failed += 1
                print(f"[{i}/{len(orders)}] ❌ ERROR {response.status_code}: {response.text[:200]}")
        except Exception as e:
            failed += 1
            print(f"[{i}/{len(orders)}] ❌ EXCEPTION: {str(e)[:100]}")

    print(f"\n✅ Успешно: {success}, ❌ Ошибок: {failed}")

if __name__ == "__main__":
    load_orders()