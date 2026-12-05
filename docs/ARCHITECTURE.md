# Telegram Analyzer — Архитектура и модели данных (Этап 1)

## 1. Общие принципы
- **100% локальная обработка**: никакие сообщения, метаданные или статистика не покидают локальную машину. Отсутствуют внешние AI-API, облачное хранение и телеметрия.
- **Модульность и расширяемость**: парсинг отделён от нормализации, нормализация — от аналитики, а аналитические модули работают исключительно поверх единой модели `NormalizedMessage`. Добавление новых источников (например, WhatsApp) сводится к реализации нового класса-адаптера `BaseChatParser`.
- **Поэтапный пайплайн с кэшированием**: тяжёлые вычисления кэшируются в SQLite по хешу исходных данных и параметрам конфигурации, а обработка больших архивов выполняется поэтапно с отслеживанием прогресса и поддержкой отмены.

---

## 2. Структура проекта

```text
Visualizatorka/
├── config/
│   └── analyzer.default.json        # Централизованная конфигурация алгоритмов
├── docs/
│   ├── ARCHITECTURE.md              # Архитектура, модели, формулы и API
│   └── DESIGN_SYSTEM.md             # Визуальная система (Dark Purple Bento UI)
├── backend/
│   ├── app/
│   │   ├── main.py                  # Точка входа FastAPI + CORS (localhost)
│   │   ├── core/
│   │   │   ├── config.py            # Загрузка и валидация config/analyzer.default.json
│   │   │   └── jobs.py              # Менеджер фоновых задач, прогресса и отмены
│   │   ├── models/
│   │   │   ├── message.py           # NormalizedMessage, Attachment, Participant, ChatMeta
│   │   │   └── analytics.py         # Pydantic-схемы ответов всех аналитических модулей
│   │   ├── database/
│   │   │   ├── schema.py            # DDL SQLite + индексы + миграции
│   │   │   └── repository.py        # Пакетная запись, выборки, Message Explorer, удаление
│   │   ├── parser/
│   │   │   ├── base.py              # Абстрактный BaseChatParser
│   │   │   └── telegram_json.py     # Потоковый/устойчивый парсер Telegram Desktop JSON
│   │   ├── normalizer/
│   │   │   ├── message_normalizer.py # Единая нормализация сообщений и дат
│   │   │   └── text_normalizer.py   # Очистка, токенизация, лемматизация (RU/UK), стоп-слова
│   │   ├── analytics/
│   │   │   ├── statistics.py        # Общая статистика и сравнение участников
│   │   │   ├── sessions.py          # Разбиение на сессии по настраиваемому порогу
│   │   │   ├── time_analysis.py     # Периоды суток, часы, дни недели, матрица 7x24, месяцы
│   │   │   ├── streaks.py           # Совместные и общие серии активных дней
│   │   │   ├── text_analysis.py     # Топ слов (raw/norm), n-граммы, эмодзи, словарь участников
│   │   │   ├── tfidf_analyzer.py    # TF-IDF по периодам + повторяющиеся фразы/мемы
│   │   │   ├── activity_detection.py# Всплески (Z-score, сопоставимые окна), быстрые ответы, паузы
│   │   │   ├── sentiment.py         # Словарно-контекстная тональность (RU/UK + эмодзи + отрицания)
│   │   │   └── highlights.py        # Объединение событий, дедупликация, Score, объяснения
│   │   └── api/
│   │       ├── chats.py             # Импорт, список чатов, удаление, прогресс
│   │       ├── analytics.py         # Эндпоинты аналитических разделов и пересчёта
│   │       ├── explorer.py          # Постраничный поиск и контекст сообщений
│   │       └── settings.py          # Чтение/обновление локальной конфигурации
│   ├── tests/                       # pytest + синтетические переписки с известными метриками
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── components/              # UI-примитивы (кнопки, карточки, модалки, бейджи)
    │   ├── layouts/                 # Sidebar + Topbar + Theme/Chat shell
    │   ├── pages/                   # 8 разделов (Overview ... Settings)
    │   ├── charts/                  # Обёртки над Apache ECharts с темой (Dark/Light)
    │   ├── hooks/                   # Кастомные хуки загрузки и фильтрации
    │   ├── services/                # HTTP-клиент к локальному FastAPI
    │   ├── store/                   # Состояние выбранного чата, фильтров и темы
    │   └── types/                   # TypeScript-интерфейсы (зеркало Pydantic-моделей)
    ├── package.json
    └── vitest.config.ts
```

---

## 3. Единая модель нормализованного сообщения (`NormalizedMessage`)

Все аналитические модули работают **только** с этим представлением:

| Поле | Тип | Описание |
|---|---|---|
| `id` | `str` | Внутренний составной ключ `{chat_id}:{source_msg_id}` |
| `source_message_id` | `int \| str` | Оригинальный ID сообщения в источнике |
| `chat_id` | `str` | Идентификатор переписки |
| `source_type` | `str` | Источник (`telegram_json`, в будущем `whatsapp_txt` и др.) |
| `message_type` | `Literal["message", "service"]` | Обычное сообщение или служебное событие |
| `sender_id` | `str \| None` | Нормализованный ID автора (`user123` и т.п.) |
| `sender_name` | `str` | Отображаемое имя участника |
| `timestamp` | `datetime` | Время отправки (ISO 8601 с учётом локальной TZ) |
| `timestamp_unix` | `int` | Unix-время в секундах (для быстрой сортировки и индексации) |
| `text` | `str` | Плоский извлечённый текст (из строки или массива `text_entities`) |
| `has_text` | `bool` | Наличие осмысленного текстового содержимого |
| `char_count` | `int` | Длина текста в символах (0 для нетекстовых без подписи) |
| `word_count` | `int` | Количество слов (только для `has_text == True`) |
| `media_type` | `str \| None` | `photo`, `video`, `voice_message`, `video_message`, `document`, `sticker`, `audio`, `animation`, `None` |
| `is_forwarded` | `bool` | Признак пересланного сообщения |
| `forwarded_from` | `str \| None` | Источник пересылки, если указан |
| `reply_to_message_id` | `int \| str \| None` | ID исходного сообщения при ответе |
| `service_action` | `str \| None` | Тип служебного события (`pin_message`, `invite_members` и т.д.) |
| `raw_metadata` | `dict` | Необязательные доп. поля источника (реакции, длительность голоса и др.) |

---

## 4. Схема SQLite и индексы

Используется режим `WAL` (`PRAGMA journal_mode=WAL;`) и `FOREIGN KEY` с `ON DELETE CASCADE` для мгновенного и чистого удаления чата:
- `chats (id PK, name, chat_type, source_format, imported_at, first_message_ts, last_message_ts, total_messages, service_messages, participants_json, file_hash)`
- `participants (chat_id, sender_id, sender_name, message_count, PK(chat_id, sender_id))`
- `messages (seq INTEGER PRIMARY KEY AUTOINCREMENT, id UNIQUE, chat_id, source_message_id, message_type, sender_id, sender_name, timestamp_iso, timestamp_unix, local_date, local_hour, local_weekday, text, has_text, char_count, word_count, media_type, is_forwarded, forwarded_from, reply_to_message_id, service_action, raw_metadata_json)`
- `analysis_cache (chat_id, module_name, config_hash, computed_at, payload_json, PK(chat_id, module_name, config_hash))`

Индексы:
- `idx_messages_chat_ts ON messages(chat_id, timestamp_unix, seq)` — быстрая хронологическая выборка, сессии, слайсинг и пагинация.
- `idx_messages_chat_sender ON messages(chat_id, sender_id, timestamp_unix)` — фильтрация по автору.
- `idx_messages_chat_date ON messages(chat_id, local_date)` — быстрый расчёт серий и фильтрация по датам.
- `idx_messages_chat_source_id ON messages(chat_id, source_message_id)` — мгновенный переход по `reply_to_message_id` и из Bright Moments.
- `idx_messages_chat_media ON messages(chat_id, media_type)` — фильтрация по типу содержимого.

---

## 5. Формулы и принципы расчёта метрик

### 5.1. Общая статистика (`statistics.py`)
- Служебные сообщения (`message_type == "service"`) **исключаются** из счётчиков пользовательских сообщений, слов, символов и активных дней, но учитываются в отдельном счётчике `service_messages_count`.
- **Вложения без текста** (`has_text == False` и `media_type is not None`) считаются в общем количестве сообщений участника и медиастатистике, но **не участвуют** в `word_count`, `char_count`, расчёте `avg_message_length` и текстовой статистике.
- `avg_message_length_chars = sum(char_count for text messages) / count(text messages)`.
- `avg_messages_per_active_day = total_user_messages / active_days_count`.
- `avg_messages_per_calendar_day = total_user_messages / ((last_date - first_date).days + 1)`.
- Разница между участниками (для 2+ участников): абсолютная разница и разница в процентных пунктах от топ-1.

### 5.2. Сессии общения (`sessions.py`)
- Сообщения сортируются по `(timestamp_unix, seq)` — при совпадении временных меток сохраняется исходный порядок экспорта.
- Разрыв: `delta = curr.timestamp_unix - prev.timestamp_unix`. Если `delta > gap_threshold_hours * 3600`, начинается новая сессия.
- **Продолжительность сессии**: `last_msg.timestamp_unix - first_msg.timestamp_unix` (строго разница между первым и последним сообщением, не сумма интервалов).
- **Средний интервал внутри сессии**: при `n >= 2` сообщений равен `duration_seconds / (n - 1)`.
- **Самая продолжительная пауза**: `max(next_session.start_ts - prev_session.end_ts)`.

### 5.3. Анализ времени суток (`time_analysis.py`)
- Периоды (по локальному времени пользователя):
  - `morning`: `[06:00, 11:59]`
  - `day`: `[12:00, 17:59]`
  - `evening`: `[18:00, 23:59]`
  - `night`: `[00:00, 05:59]`
- Матрица `7 × 24`: `weekday (0=Пн .. 6=Вс) × hour (0..23)` — точное количество пользовательских сообщений в каждой ячейке.
- Сессия относится к тому периоду суток, в который попало её **первое** сообщение.

### 5.4. Серии общения (`streaks.py`)
- Днём считается календарная дата `local_date` (YYYY-MM-DD), в которой было отправлено хотя бы 1 пользовательское сообщение (`message_type == "message"`). Служебные события не делают день активным.
- **Общая серия (`shared_any`)**: день активен, если написал хотя бы 1 участник.
- **Совместная серия (`joint_all`)**: день активен, если в этот день написали **все** основные участники переписки (для личного диалога — оба участника; для группы с N>2 участниками — минимум 2 разных участника или все выбранные; в UI отображается пояснение).
- Подряд идущие даты (`date_i - date_{i-1} == 1 day`) образуют серию.
- **Самый продолжительный перерыв**: `max((date_i - date_{i-1}).days - 1)` между последовательными активными днями.

### 5.5. Анализ текста и TF-IDF (`text_analysis.py`, `tfidf_analyzer.py`)
- Поддержка RU, UK и EN:
  - Нижний регистр, унификация `ё -> е` (опционально для матчинга, сохраняя оригинал в raw-режиме), удаление URL, упоминаний `@user`, пунктуации.
  - Стоп-слова для русского и украинского языков (включая разговорные частицы/местоимения/междометия).
  - Лемматизация через `pymorphy3` (если словари доступны) с детерминированным стемминг-фоллбеком для RU/UK.
  - Раздельный режим: **Исходные слова** vs **Нормализованные слова**.
- TF-IDF (`scikit-learn` `TfidfVectorizer` с `ngram_range=(1, 2)`): документы формируются группировкой по `day` / `week` / `month` / `session`, выявляя характерные для периода термины относительно всего архива.

### 5.6. Всплески активности (`activity_detection.py`)
- Скользящие/фиксированные окна длительностью `window_minutes` (по умолчанию 30 мин).
- **Сравнение с сопоставимым временем суток**: базовые среднее и стандартное отклонение (`Z = (x - μ_period) / max(σ_period, ε)`) вычисляются отдельно по бакетам сопоставимого периода суток (`morning/day/evening/night`), чтобы ночной диалог не проигрывал дневному или наоборот, а обычный вечерний пик не вызывал ложных срабатываний.
- Дополнительно проверяются: серии быстрых ответов (`delta <= fast_reply_threshold_sec` со сменой автора), возобновление после паузы (`>= pause_rekindle_hours`), аномально длинные сообщения (`Z >= long_message_z_threshold` и `len >= min_long_message_chars`), всплески эмодзи/капса/восклицаний.

### 5.7. Эмоциональные пики (`sentiment.py`)
- Словарно-контекстная модель для RU, UK и эмодзи с учётом:
  - отрицаний (`не`, `нет`, `ні`, `без`, `никогда` — инверсия веса в окне 2 токенов),
  - усилителей (`очень`, `дуже`, `супер`, `крайне`, `капец`),
  - маркеров юмора/иронии (`хаха`, `ахах`, `ржу`, `лол`, `😂`, `🤣`, `)))`).
- Классификация окна в `Positive Peak`, `Negative Peak`, `Excitement`, `Tension`, `Humor`.
- Все результаты помечаются как эвристическая лексико-эмодзи оценка текста, а не интерпретация реальных психологических состояний.

### 5.8. Объединение Bright Moments (`highlights.py`)
- События разных детекторов, пересекающиеся по времени или разделённые менее чем на `merge_overlap_minutes`, объединяются в единый `BrightMoment`.
- Итоговый **Score** (нормирован в шкалу `0..100`):
  $$\text{Score}_{\text{raw}} = \sum_{k=1}^{m} w_k \cdot s_k \cdot \gamma^{k-1}$$
  где $s_k \in [0, 1]$ — нормированные силы сигналов, отсортированные по убыванию вклада, $w_k$ — веса из конфигурации, $\gamma = \text{correlation\_dampening} \in (0, 1]$ — коэффициент демпфирования коррелированных сигналов.
- В каждую карточку сохраняются: список сработавших метрик, их сырые значения, пороговые ориентиры, ключевые слова и текстовое объяснение расчёта.

---

## 6. REST API (локальный FastAPI `http://127.0.0.1:8000`)
- `POST /api/chats/import` — импорт 1 или нескольких Telegram JSON (мультизагрузка/объединение), возвращает `job_id`.
- `GET /api/jobs/{job_id}` — статус, текущий этап (1..7), процент прогресса, возможность `POST /api/jobs/{job_id}/cancel`.
- `GET /api/chats` — список локальных переписок.
- `GET /api/chats/{chat_id}` — метаданные переписки и участников.
- `DELETE /api/chats/{chat_id}` — полное удаление переписки и её кэша.
- `DELETE /api/database` — полная очистка локальной SQLite БД.
- `GET /api/chats/{chat_id}/overview` — сводка для Bento Overview.
- `GET /api/chats/{chat_id}/statistics` — детальная статистика и сравнение участников.
- `GET /api/chats/{chat_id}/sessions?gap_hours=4` — сессии и агрегаты.
- `GET /api/chats/{chat_id}/time-analysis?tz_offset=...` — периоды суток, часы, 7×24, месяцы.
- `GET /api/chats/{chat_id}/streaks` — совместные и общие серии + календарь.
- `GET /api/chats/{chat_id}/text-analysis?mode=normalized` — слова, n-граммы, эмодзи, словарь.
- `GET /api/chats/{chat_id}/bright-moments` — фильтруемые/сортируемые Bright Moments + контекст.
- `GET /api/chats/{chat_id}/messages` — пагинация, поиск, фильтры, прыжок к `around_seq` / `around_source_id`.
- `GET /api/config` & `PUT /api/config` — чтение и сохранение локальных параметров алгоритмов.
