import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import json
import os

NUM_TRANSACTIONS = 80000
NUM_COUNTERPARTIES = 5000
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2024, 12, 31)

CATEGORIES = {
    "1": {"name": "Продукты питания", "keywords": ["магазин", "супермаркет", "еда", "продукты", "пятерочка"]},
    "2": {"name": "Транспорт", "keywords": ["такси", "яндекс такси", "автобус", "метро", "транспорт"]},
    "3": {"name": "Коммунальные услуги", "keywords": ["жкх", "коммуналка", "электричество", "вода", "газ"]},
    "4": {"name": "Связь и интернет", "keywords": ["интернет", "связь", "теле2", "билайн", "мтс"]},
    "5": {"name": "Рестораны и кафе", "keywords": ["ресторан", "кафе", "кофейня", "столовая", "бургер"]},
    "6": {"name": "Одежда и обувь", "keywords": ["одежда", "обувь", "wildberries", "ozon", "lamoda"]},
    "7": {"name": "Аптеки", "keywords": ["аптека", "лекарства", "здоровье", "вета"]},
    "8": {"name": "Развлечения", "keywords": ["кино", "театр", "концерт", "боулинг"]},
    "9": {"name": "Образование", "keywords": ["курсы", "университет", "школа", "образование"]},
    "10": {"name": "Красота", "keywords": ["салон красоты", "парикмахерская", "маникюр", "косметика"]},
    "11": {"name": "Спорт", "keywords": ["спортзал", "фитнес", "тренажерный зал", "бассейн"]},
    "12": {"name": "Авиабилеты", "keywords": ["авиабилеты", "самолет", "авиа", "fly"]},
    "13": {"name": "Отели", "keywords": ["отель", "гостиница", "хостел", "бронирование"]},
    "14": {"name": "Страхование", "keywords": ["страховка", "страхование", "полис"]},
    "15": {"name": "Налоги", "keywords": ["налог", "ипн", "соцналог", "налоги"]},
    "16": {"name": "Зарплата", "keywords": ["зарплата", "аванс", "оклад", "зп"]},
    "17": {"name": "Аренда", "keywords": ["аренда", "ренда", "съем", "квартплата"]},
    "18": {"name": "Строительство", "keywords": ["стройка", "ремонт", "строительные материалы"]},
    "19": {"name": "Медицина", "keywords": ["больница", "поликлиника", "врач", "анализы"]},
    "20": {"name": "Благотворительность", "keywords": ["пожертвование", "благотворительность", "помощь"]}
}

def calculate_checksum(bin_str):
    weights = [1, 2, 3, 4, 5, 6, 7, 8, 9, 3, 4]
    total = sum(int(bin_str[i]) * weights[i] for i in range(11))
    remainder = total % 11
    if remainder == 10:
        remainder = 0
    return remainder

def generate_valid_bin():
    while True:
        first_11 = ''.join([str(random.randint(0, 9)) for _ in range(11)])
        checksum = calculate_checksum(first_11)
        full_bin = first_11 + str(checksum)
        return full_bin

def generate_transactions():
    transactions = []
    counterparties = [generate_valid_bin() for _ in range(NUM_COUNTERPARTIES)]
    
    for i in range(NUM_TRANSACTIONS):
        sender = random.choice(counterparties)
        receiver = random.choice(counterparties)
        
        while sender == receiver:
            receiver = random.choice(counterparties)
        
        random_days = random.randint(0, (END_DATE - START_DATE).days)
        date = START_DATE + timedelta(days=random_days)
        
        amount = np.random.lognormal(mean=10, sigma=2)
        
        category_id = random.choice(list(CATEGORIES.keys()))
        keyword = random.choice(CATEGORIES[category_id]['keywords'])
        description = f"{keyword} {random.choice(['оплата', 'перевод', 'счет', 'услуги'])}"
        
        doc_type = random.choice(['invoice', 'receipt', 'contract', 'payment_order'])
        
        if random.random() < 0.05:
            sender = sender[:-1] + str(random.randint(0, 9))
        
        transactions.append({
            'sender_id': sender,
            'receiver_id': receiver,
            'date': date.strftime('%Y-%m-%d'),
            'amount_kzt': round(amount, 2),
            'description': description,
            'doc_type': doc_type
        })
        
        if (i + 1) % 20000 == 0:
            print(f"Generated {i + 1} transactions...")
    
    return pd.DataFrame(transactions)

def main():
    os.makedirs('data', exist_ok=True)
    
    print("Generating transactions...")
    df = generate_transactions()
    df.to_csv('data/transactions.csv', index=False)
    print(f"Saved {len(df)} transactions")
    
    with open('data/categories.json', 'w', encoding='utf-8') as f:
        json.dump(CATEGORIES, f, ensure_ascii=False, indent=2)
    print("Saved categories.json")
    
    print("Done!")

if __name__ == "__main__":
    main()