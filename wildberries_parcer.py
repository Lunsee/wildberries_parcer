import requests
import pandas as pd
import time

def fetch_card_json(nm_id, headers, max_basket=30, timeout=5):
    """Возвращает JSON карточки по nm_id, перебирая basket-адреса до успешного запроса"""
    vol = nm_id // 100000
    part = nm_id // 1000

    for basket in range(1, max_basket + 1):
        url = f"https://basket-{basket}.wbbasket.ru/vol{vol}/part{part}/{nm_id}/info/ru/card.json"
        print(f"[DEBUG] Попытка basket={basket}, URL={url}")
        try:
            r = requests.get(url, headers=headers, timeout=timeout)
            print(f"[DEBUG] Response {r.status_code} for nm_id {nm_id}")
            if r.status_code == 200:
                return r.json()
        except requests.exceptions.RequestException as e:
            print(f"[ERROR] RequestException for nm_id {nm_id}, basket {basket}: {e}")
            continue
    print(f"[WARNING] Не удалось получить card JSON для nm_id {nm_id} после {max_basket} попыток")
    return None


def fetch_wb_products(query, sleep_sec=0.5):
    """Парсит Wildberries и возвращает DataFrame с товарами с подробной отладкой"""
    search_url = "https://search.wb.ru/exactmatch/ru/common/v18/search"
    params = {
        "appType": 1,
        "curr": "rub",
        "dest": -1257786,
        "lang": "ru",
        "page": 1,
        "query": query,
        "resultset": "catalog",
        "sort": "popular",
        "spp": 100
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
        "Referer": "https://www.wildberries.ru/",
        "Origin": "https://www.wildberries.ru"
    }

    print("[INFO] Выполняем поиск товаров...")
    response = requests.get(search_url, params=params, headers=headers)
    print(f"[DEBUG] Поиск: статус {response.status_code}")
    if response.status_code != 200:
        raise Exception(f"Ошибка поиска: {response.status_code}")

    data = response.json()
    products = data.get("products", [])
    print(f"[INFO] Найдено товаров: {len(products)}")

    items = []

    for i, p in enumerate(products, start=1):
        nm_id = p.get("id")
        product_url = f"https://www.wildberries.ru/catalog/{nm_id}/detail.aspx"
        print(f"[INFO] Обрабатываем {i}/{len(products)}: nm_id={nm_id}")

        # Получаем карточку
        card_data = fetch_card_json(nm_id, headers)
        if not card_data:
            print(f"[WARNING] Пропускаем nm_id {nm_id}")
            continue

        # Название, описание, артикул WB
        name = card_data.get("imt_name")
        description = card_data.get("description")
        vendor_code = card_data.get("vendor_code")

        # Ссылки на картинки
        pics_count = p.get("pics", 0)
        images = [f"https://images.wbstatic.net/c516x688/new/{nm_id // 100000}{nm_id}/-{i}.jpg" for i in range(1, pics_count+1)]
        images_str = ",".join(images)

        # Характеристики
        options = card_data.get("options", [])
        characteristics = [{"name": opt.get("name"), "value": opt.get("value")} for opt in options]

        # Селлер
        supplier_name = p.get("supplier")
        supplier_id = p.get("supplierId")
        supplier_url = f"https://www.wildberries.ru/seller/{supplier_id}"

        # Размеры
        sizes = [s.get("origName") for s in p.get("sizes", []) if s.get("origName")]
        sizes_str = ",".join(sizes)

        # Остатки, рейтинг, отзывы
        stock = p.get("totalQuantity", 0)
        rating = p.get("reviewRating", 0)
        feedbacks = p.get("feedbacks", 0)
        price = p.get("sizes", [{}])[0].get("price", {}).get("product", 0)/100

        item = {
            "Ссылка на товар": product_url,
            "Артикул WB": vendor_code,
            "Название": name,
            "Цена": price,
            "Описание": description,
            "Ссылки на изображения": images_str,
            "Характеристики": characteristics,
            "Название селлера": supplier_name,
            "Ссылка на селлера": supplier_url,
            "Размеры": sizes_str,
            "Остатки": stock,
            "Рейтинг": rating,
            "Отзывы": feedbacks
        }

        items.append(item)
        print(f"[INFO] Добавлено {len(items)} товаров")
        time.sleep(sleep_sec)

    df = pd.DataFrame(items)
    df.to_csv("wb_products.csv", index=False, encoding="utf-8-sig")
    print("[INFO] Сохранено wb_products.csv")
    return df


# Пример использования
df = fetch_wb_products("пальто из натуральной шерсти")
print(df.head())