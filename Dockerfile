FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# tzdata — чтобы контейнер понимал переменную TZ (как в
# bot-translator-memorizer: время в логах/даты игры — локальные)
RUN apt-get update \
 && apt-get install -y --no-install-recommends tzdata \
 && rm -rf /var/lib/apt/lists/*

# Зависимости — отдельным слоем (кэш при пересборке кода)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Код игры + ASCII-арт BBS (1.BBS-10.BBS, CP866)
COPY . .

# Каталог сейвов и логов (на хосте монтируются томами)
RUN mkdir -p saves logs

CMD ["python", "run_bot.py"]
