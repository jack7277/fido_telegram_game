FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Зависимости — отдельным слоем (кэш при пересборке кода)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Код игры + ASCII-арт BBS (1.BBS-10.BBS, CP866)
COPY . .

# Каталог сейвов и логов (на хосте монтируются томами)
RUN mkdir -p saves logs

CMD ["python", "run_bot.py"]
