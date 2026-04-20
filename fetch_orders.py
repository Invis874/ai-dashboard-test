import json
import os
import requests
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

# RetailCRM
RETAILCRM_URL = os.getenv("RETAILCRM_URL", "")
RETAILCRM_API_KEY = os.getenv("RETAILCRM_API_KEY", "")

# Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")
SUPABASE_ACCESS_TOKEN = os.getenv("SUPABASE_ACCESS_TOKEN", "")  # Токен из .env
SUPABASE_PROJECT_ID = os.getenv("SUPABASE_PROJECT_ID", "")      # ID проекта из .env


def fetch_orders_from_retailcrm():
    """Получает заказы из RetailCRM API"""
    if not all([RETAILCRM_URL, RETAILCRM_API_KEY]):
        print("Ошибка: Не указаны переменные RetailCRM")
        return []

    api_url = f"{RETAILCRM_URL}/api/v5/orders"

    params = {
        "apiKey": RETAILCRM_API_KEY,
        "page": 1,
        "perPage": 100
    }

    all_orders = []
    page = 1

    while True:
        try:
            response = requests.get(api_url, params=params, timeout=60)
            response.raise_for_status()

            data = response.json()

            # 🔥 Отладочная информация
            print(f"   Код ответа: {response.status_code}")

            orders = data.get("orders", [])
            if not orders:
                break

            for o in orders:
                if isinstance(o, str):
                    o = json.loads(o)
                all_orders.append(o)

            print(f"Получено заказов: {len(all_orders)}")

            # Проверяем пагинацию
            pagination = data.get("pagination", {})
            if pagination:
                current_page = pagination.get("currentPage", page)
                total_pages = pagination.get("totalPageCount", 0)
                print(f"   Пагинация: страница {current_page} из {total_pages}")
                
                if current_page >= total_pages:
                    print("   Достигнута последняя страница")
                    break
            else:
                # Если нет pagination, используем total (но total может не быть)
                total = data.get("total", 0)
                if len(all_orders) >= total > 0:
                    print("   Получены все заказы по total")
                    break

            page += 1
            params["page"] = page

        except Exception as e:
            print(f"Ошибка при загрузке страницы {page}: {e}")
            break

    return all_orders


def create_orders_table_via_api():
    """Создает таблицу orders через Management API Supabase"""
    if not all([SUPABASE_ACCESS_TOKEN, SUPABASE_PROJECT_ID]):
        print("Ошибка: Не указаны SUPABASE_ACCESS_TOKEN или SUPABASE_PROJECT_ID")
        print("Добавьте их в .env файл")
        return False

    # Читаем SQL из файла
    try:
        with open("create_orders_table.sql", "r", encoding="utf-8") as f:
            sql = f.read()
    except FileNotFoundError:
        print("Ошибка: Файл create_orders_table.sql не найден")
        return False

    # API endpoint для выполнения SQL
    url = f"https://api.supabase.com/v1/projects/{SUPABASE_PROJECT_ID}/database/query"
    
    headers = {
        "Authorization": f"Bearer {SUPABASE_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "query": sql
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        # 🔥 ИСПРАВЛЕНИЕ: 200 и 201 считаем успехом
        if response.status_code in [200, 201]:
            print("✅ Таблица orders успешно создана")
            return True
        else:
            print(f"❌ Ошибка создания таблицы: {response.status_code}")
            print(f"Ответ: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка при запросе к Management API: {e}")
        return False


def check_table_exists(supabase: Client):
    """Проверяет существование таблицы orders"""
    try:
        supabase.table("orders").select("*").limit(1).execute()
        return True
    except Exception as e:
        if "Could not find the table" in str(e):
            return False
        else:
            # Другая ошибка (например, нет соединения)
            raise


def save_orders_to_supabase(orders: list):
    """Сохраняет заказы в Supabase"""
    if not all([SUPABASE_URL, SUPABASE_KEY]):
        print("Ошибка: Не указаны переменные Supabase")
        return 0

    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

    # Проверяем существование таблицы
    if not check_table_exists(supabase):
        print("Таблица orders не найдена. Создаю...")
        if create_orders_table_via_api():
            print("Повторная проверка...")
            import time
            time.sleep(3)  # Ждем 3 секунды, чтобы API обработал создание
            # Пробуем сбросить кэш схемы, выполнив любой запрос
            try:
                supabase.table("orders").select("*").limit(0).execute()
            except:
                pass
                
            time.sleep(2)  # Дополнительная задержка
            
            if check_table_exists(supabase):
                print("✅ Таблица успешно создана и доступна")
            else:
                print("⚠️ Таблица создана, но пока недоступна через клиент")
                print("💡 Продолжаем сохранение...")
        else:
            print("❌ Не удалось создать таблицу автоматически")
            print("\n💡 Ручное создание:")
            print("1. Зайди в https://supabase.com/dashboard")
            print("2. Открой свой проект → SQL Editor")
            print("3. Выполни SQL из файла create_orders_table.sql")
            return 0

    success = 0
    failed = 0
    updated = 0

    for order in orders:
        try:
            order_data = {
                "ext_id": order.get("id"),
                "number": order.get("number"),
                "created_at": order.get("createdAt"),
                "status": order.get("status"),
                "order_type": order.get("orderType"),
                "order_method": order.get("orderMethod"),
                "currency": order.get("currency", "RUB"),
                "total_price": order.get("summ") or order.get("totalSumm") or 0,
                "customer": json.dumps(order.get("customer"), ensure_ascii=False) if order.get("customer") else None,
                "first_name": order.get("firstName"),
                "last_name": order.get("lastName"),
                "phone": order.get("phone"),
                "email": order.get("email"),
                "items": json.dumps(order.get("items", []), ensure_ascii=False),
                "delivery": json.dumps(order.get("delivery", {}), ensure_ascii=False) if order.get("delivery") else None,
                "slug": order.get("slug"),
                "raw_data": json.dumps(order, ensure_ascii=False)
            }

            result = supabase.table("orders").upsert(
                order_data, 
                on_conflict="ext_id"
            ).execute()

            # Проверяем, была ли операция обновлением или вставкой
            if result.data:
                # Если запись уже существовала, это обновление
                if len(result.data) > 0 and result.data[0].get('ext_id'):
                    updated += 1
                success += 1
            else:
                failed += 1
                print(f"❌ Ошибка заказа {order.get('id')}: нет данных в ответе")

        except Exception as e:
            failed += 1
            error_msg = str(e)
            # Не выводим ошибку дубликата, если upsert сработал
            if "duplicate key" not in error_msg:
                print(f"❌ Ошибка заказа {order.get('id', 'UNKNOWN')}: {error_msg[:100]}")

    print(f"\n✅ Успешно сохранено: {success} (вставлено/обновлено), ❌ Ошибок: {failed}")
    if updated > 0:
        print(f"🔄 Из них обновлено: {updated}")

    return success


def main():
    print("=" * 50)
    print("Загрузка заказов из RetailCRM в Supabase")
    print("=" * 50)
    
    print("\n1. Загрузка заказов из RetailCRM...")
    orders = fetch_orders_from_retailcrm()

    if not orders:
        print("Нет заказов для загрузки")
        return

    print(f"\n2. Получено {len(orders)} заказов")
    
    print("\n3. Сохранение в Supabase...")
    saved = save_orders_to_supabase(orders)
    
    print(f"\n4. Готово: {saved} заказов сохранено")
    print("=" * 50)


if __name__ == "__main__":
    main()