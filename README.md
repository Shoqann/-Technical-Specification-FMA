# Загрузка зависимости 
pip install -r requirements.txt

# Запуск и загрузка данных
python scripts/generate_data.py
python scripts/load_data.py

#  -- Выбрана Ветка B - Backend --  

# Запуск самого кода
uvicorn main:app --reload

# Запуск теста 
pytest test_api.py -v

# Входные данные положить в коренную папку

# Выводы
FastAPI с тремя эндпоинтами
Pytest тесты
Валидация БИН/ИИН с контрольной суммой
Jupyter notebook для показа данных + Docker compose