import pandas as pd

# Чтение CSV файла
df = pd.read_csv('wb_products.csv', encoding='utf-8')  # или encoding='cp1251' для русских букв

# Сохранение в XLSX
df.to_excel('wb_products.xlsx', index=False)