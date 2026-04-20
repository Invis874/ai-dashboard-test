import os
import time
import requests
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# RetailCRM
RETAILCRM_URL = os.getenv("RETAILCRM_URL", "")
RETAILCRM_API_KEY = os.getenv("RETAILCRM_API_KEY", "")


def get_last_order_id():
    try:
        with open("last_order_id.txt", "r") as f:
            return int(f.read().strip())
    except:
        return 0


def save_last_order_id(order_id):
    with open("last_order_id.txt", "w") as f:
        f.write(str(order_id))


def get_orders_from_retailcrm():
    """Получает заказы из RetailCRM API (правильный формат)"""
    url = f"{RETAILCRM_URL}/api/v5/orders"
    
    # 🔥 ИСПРАВЛЕНО: используем perPage, а не limit
    params = {
        "apiKey": RETAILCRM_API_KEY,
        "page": 1,
        "perPage": 100  # Максимум за один запрос
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        orders = data.get("orders", [])
        
        # 🔥 Отладочная информация
        print(f"✅ Успешно получено {len(orders)} заказов")
        
        return orders
        
    except requests.exceptions.HTTPError as e:
        print(f"❌ Ошибка HTTP: {e}")
        if response.status_code == 400:
            print("   Причина: неверный формат запроса или параметры API")
            print("   Проверьте правильность API ключа и параметров")
        return []
    except Exception as e:
        print(f"❌ Ошибка подключения к RetailCRM: {e}")
        return []


def print_notification(order):
    """Выводит красивое уведомление в консоль"""
    total = order.get("summ") or order.get("totalSumm", 0)
    
    print("\n" + "=" * 60)
    print("🔔 НОВЫЙ ЗАКАЗ > 50 000 ₸ 🔔")
    print("=" * 60)
    print(f"  ID заказа:    {order.get('id')}")
    print(f"  Номер заказа: {order.get('number', 'N/A')}")
    print(f"  Клиент:       {order.get('firstName', '')} {order.get('lastName', '')}")
    print(f"  Телефон:      {order.get('phone', 'N/A')}")
    print(f"  Сумма:        {total:,.0f} ₸")
    print(f"  Статус:       {order.get('status', 'new')}")
    print(f"  Дата:         {order.get('createdAt', 'N/A')}")
    print(f"  Время:        {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 60)
    
    # Дополнительная информация о товарах
    items = order.get("items", [])
    if items:
        print("\n📦 Товары в заказе:")
        for item in items:
            name = item.get('offer', {}).get('name') or item.get('productName', 'Неизвестно')
            quantity = item.get('quantity', 1)
            price = item.get('initialPrice', 0)
            print(f"  • {name} — {quantity} шт. x {price:,.0f} ₸")
    print("=" * 60 + "\n")


def main():
    print("=" * 60)
    print("🛒 МОНИТОРИНГ ЗАКАЗОВ > 50 000 ₸")
    print("=" * 60)
    print(f"RetailCRM: {RETAILCRM_URL}")
    print(f"Статус: Активен, проверка каждые 30 секунд")
    print("-" * 60)
    
    last_id = get_last_order_id()
    print(f"Последний обработанный ID: {last_id}\n")
    
    while True:
        try:
            orders = get_orders_from_retailcrm()
            
            if orders:
                for order in orders:
                    order_id = order.get("id")
                    total = order.get("summ") or order.get("totalSumm", 0)
                    
                    if order_id and order_id > last_id and total > 50000:
                        print_notification(order)
                        
                        if order_id > last_id:
                            last_id = order_id
                            save_last_order_id(last_id)
                            print(f"💾 Сохранён ID: {last_id}\n")
            
            # Индикатор работы
            print(f"⏳ {datetime.now().strftime('%H:%M:%S')} - ожидание заказов...", end="\r")
            time.sleep(30)
            
        except KeyboardInterrupt:
            print("\n\n👋 Мониторинг остановлен пользователем")
            break
        except Exception as e:
            print(f"\n❌ Критическая ошибка: {e}")
            print("Перезапуск через 30 секунд...")
            time.sleep(30)


if __name__ == "__main__":
    main()