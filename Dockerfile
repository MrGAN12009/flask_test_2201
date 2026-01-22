# Используем официальный образ Python
FROM python:3.11-slim

# Устанавливаем рабочую директорию
WORKDIR /app

# Копируем файл зависимостей
COPY requirements.txt .

# Устанавливаем зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Копируем все файлы проекта
COPY . .

# Создаём директорию для базы данных
RUN mkdir -p instance

# Открываем порт 5000
EXPOSE 5000
#forumcodes.ru -> ip:443(https)/80(http)

# Устанавливаем переменные окружения
ENV FLASK_APP=app.py
ENV PYTHONUNBUFFERED=1
ENV FLASK_ENV=production
ENV SECRET_KEY=soidufuoidfhgipasfjsdahjjfg

# Запускаем приложение
CMD ["python", "app.py"]

