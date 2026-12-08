# HIVE Notes

Практическая работа по дисциплине «Инструменты разработчика».

## 1. Описание проекта

HIVE Notes — простое веб-приложение для создания и хранения заметок. Заметки можно добавлять через форму на сайте или через HTTP API.

За основу взят [официальный пример Docker Compose](https://docs.docker.com/compose/gettingstarted/). Вместо счётчика посещений реализованы создание и получение заметок. Для приложения подготовлены многостадийный Dockerfile, окружение Docker Compose, постоянное хранение данных и проверка готовности базы данных.

### Стек технологий

- Python 3.12
- Flask
- Redis 7
- Docker
- Docker Compose
- Git

## 2. Запуск проекта

Для запуска необходимы Git, Docker и Docker Compose. Отдельно устанавливать Python и Redis не требуется.

Из корневого каталога проекта выполните:

```bash
docker compose up -d --build --wait
```

После запуска откройте <http://localhost:8080>. На главной странице можно добавить заметку через форму и увидеть список сохранённых заметок.

Проверка состояния контейнеров:

```bash
docker compose ps
```

Остановка проекта:

```bash
docker compose down
```

Команда `down` удаляет контейнеры и сеть проекта, но сохраняет именованный том с заметками.

## 3. Веб-страница и HTTP API

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/` | Показать форму и список заметок |
| POST | `/add` | Создать заметку из формы и вернуться на главную страницу |
| GET | `/notes` | Получить заметки в формате JSON |
| POST | `/notes` | Создать заметку через JSON API |

Для проверки приложения достаточно открыть <http://localhost:8080>, ввести текст в форму и нажать «Добавить».

API можно проверить отдельно. Создание заметки:

```bash
curl -i -X POST http://localhost:8080/notes \
  -H "Content-Type: application/json" \
  -d '{"text":"My first note"}'
```

Получение заметок:

```bash
curl http://localhost:8080/notes
```

Команды `curl` выше записаны для Bash. В PowerShell для создания заметки можно использовать:

```powershell
Invoke-RestMethod -Uri 'http://localhost:8080/notes' -Method Post -ContentType 'application/json' -Body (@{ text = 'My first note' } | ConvertTo-Json)
```

## 4. Dockerfile

Используется многостадийная сборка:

- Стадия `build` устанавливает зависимости Python в каталог `/install`.
- Стадия `runtime` получает необходимые зависимости через `COPY --from=build`, копирует код приложения и задаёт команду запуска.

Итоговый образ содержит Python, необходимые библиотеки и код приложения. Промежуточные файлы стадии подготовки в него не переносятся.

Файл `requirements.txt` копируется до `app.py`. Поэтому при изменении только исходного кода Docker может взять шаг установки зависимостей из кэша.

Файл `.dockerignore` исключает из контекста сборки Git-репозиторий, локальные настройки, виртуальные окружения и временные файлы.

## 5. Docker Compose

Проект состоит из двух сервисов:

| Сервис | Назначение |
|---|---|
| `app` | Веб-приложение Flask |
| `redis` | Хранение заметок |

Порт `8080` на компьютере перенаправляется на порт `5000` контейнера `app`. Приложение обращается к Redis по адресу `redis:6379` через внутреннюю сеть Compose. Порт Redis на компьютер не публикуется.

Готовность Redis проверяется командой:

```bash
redis-cli ping
```

Сервис `app` запускается после успешной проверки готовности Redis.

Для хранения данных используется именованный том `redis-data`, подключённый к каталогу `/data` контейнера Redis. Redis запускается с механизмом AOF, который записывает изменения на диск. Список заметок создаётся при добавлении первой записи, поэтому отдельная команда создания схемы данных не требуется.

## 6. Переменные окружения

| Переменная | Значение по умолчанию |
|---|---|
| `REDIS_HOST` | `redis` |
| `REDIS_PORT` | `6379` |

Пример настроек находится в `.env.example`. При необходимости можно создать файл `.env`:

```bash
cp .env.example .env
```

При стандартных настройках файл `.env` создавать не нужно.

## 7. Эксперименты

Команды в этом разделе записаны для Bash. После добавления формы прежние маршруты API сохранились, поэтому эксперименты с `/notes` по-прежнему применимы.

### 7.1. Запуск из чистой копии

Основной проект остановлен. Репозиторий клонирован в новый каталог и запущен с другим именем проекта Compose, чтобы получить новый пустой том.

```bash
docker compose down

REPO_URL=$(git remote get-url origin)
cd ..
git clone "$REPO_URL" hive-notes-final-test
cd hive-notes-final-test

docker compose -p hive-final-test up -d --build --wait
```

Ключевые строки фактического вывода:

```text
Image hive-final-test-app         Built
Network hive-final-test_default   Created
Volume hive-final-test_redis-data Created
Container hive-final-test-redis-1 Healthy
Container hive-final-test-app-1   Healthy
```

Проверка контейнеров:

```bash
docker compose -p hive-final-test ps
```

Оба контейнера запущены. Redis имеет статус `healthy`.

Проверка пустой базы данных:

```bash
curl http://localhost:8080/notes
```

Фактический результат:

```json
{"notes":[]}
```

Создание заметки:

```bash
curl -i -X POST http://localhost:8080/notes \
  -H "Content-Type: application/json" \
  -d '{"text":"Clean installation test"}'
```

Фактический результат:

```text
HTTP/1.1 201 CREATED

{"text":"Clean installation test"}
```

Получение заметки:

```bash
curl http://localhost:8080/notes
```

Фактический результат:

```json
{"notes":["Clean installation test"]}
```

Проверка томов:

```bash
docker volume ls
```

Фрагмент фактического вывода:

```text
DRIVER    VOLUME NAME
local     hive-final-test_redis-data
local     hive-notes_redis-data
local     hive-test_redis-data
```

Вывод: проект запустился из чистой копии с новым пустым томом. Создание и чтение заметок работают без ручной настройки базы данных.

### 7.2. Проверка кэша сборки

Первоначальная сборка:

```bash
docker build --progress=plain -t hive-notes:cache-test .
```

Фрагмент фактического вывода:

```text
#10 [build 4/4] RUN pip install --no-cache-dir --prefix=/install -r requirements.txt
#10 CACHED

#11 [runtime 4/4] COPY app.py .
#11 CACHED
```

В исходный код был добавлен временный комментарий:

```bash
printf '\n# Cache experiment %s\n' "$(date +%s)" >> app.py
```

Повторная сборка:

```bash
docker build --progress=plain -t hive-notes:cache-test .
```

Фактический вывод:

```text
#7 [build 3/4] COPY requirements.txt .
#7 CACHED

#8 [build 4/4] RUN pip install --no-cache-dir --prefix=/install -r requirements.txt
#8 CACHED

#9 [runtime 3/4] COPY --from=build /install /usr/local
#9 CACHED

#10 [runtime 4/4] COPY app.py .
#10 DONE 0.0s
```

После эксперимента исходный код восстановлен:

```bash
git restore app.py
```

Вывод: при изменении `app.py` Docker заново выполнил копирование исходного кода, но использовал кэш установки зависимостей, так как `requirements.txt` не изменился.

### 7.3. Пересоздание окружения

Создание заметок:

```bash
curl -X POST http://localhost:8080/notes \
  -H "Content-Type: application/json" \
  -d '{"text":"My first note"}'

curl -X POST http://localhost:8080/notes \
  -H "Content-Type: application/json" \
  -d '{"text":"Docker practice"}'
```

Получение заметок:

```bash
curl http://localhost:8080/notes
```

Фактический результат:

```json
{"notes":["My first note","Docker practice"]}
```

Удаление и повторное создание контейнеров:

```bash
docker compose down
docker volume ls
docker compose up -d --wait
curl http://localhost:8080/notes
```

После пересоздания контейнеров обе заметки сохранились. Данные остались в именованном томе:

```text
hive-notes_redis-data
```

Вывод: `docker compose down` удаляет контейнеры и сеть проекта, но сохраняет именованный том. Новый контейнер Redis получает доступ к прежним данным.

### 7.4. Недоступность СУБД

Остановка только Redis:

```bash
docker compose stop redis
docker compose ps -a
```

Контейнер `app` продолжил работу, а контейнер Redis получил статус `Exited (0)`.

Запрос к заметкам:

```bash
curl -i http://localhost:8080/notes
```

Фактический результат:

```text
HTTP/1.1 503 SERVICE UNAVAILABLE

{"error":"Database unavailable"}
```

Диагностика:

```bash
docker compose logs --tail=20 app redis
```

Фрагмент фактического вывода:

```text
ERROR in app: Redis error: Error -5 connecting to redis:6379. No address associated with hostname.
```

Восстановление Redis:

```bash
docker compose start redis
```

Повторный запрос:

```bash
curl -i http://localhost:8080/notes
```

Фактический результат:

```text
HTTP/1.1 200 OK

{"notes":["My first note","Docker practice"]}
```

Вывод: приложение возвращает ошибку `503`, когда Redis недоступен. После запуска Redis приложение снова читает заметки без перезапуска контейнера `app`.

## 8. Заключение

Для HIVE Notes подготовлено воспроизводимое окружение. Проект запускается одной командой с помощью Docker Compose.

В работе показаны многостадийная сборка, использование кэша зависимостей, взаимодействие контейнеров через внутреннюю сеть, проверка готовности Redis, сохранение данных в именованном томе и диагностика сбоя базы данных. Выполнены все четыре эксперимента из задания.