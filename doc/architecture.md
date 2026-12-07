# AVIN Architecture

```text
avin        - public package interface (re-exports from api)
context     - central DI container (workspace + service)

api         - high-level thin user interface with defaults
app         - modular GUI applications and shared widgets
cli         - main CLI entry point

tool        - trader toolkit & runtimes: terminal, trader, backtester, analytics
engine      - stateful live/sim session engines: market data, execution

service     - stateless internal operations and storage orchestration

gateway     - broker and crypto exchange adapters, backtest simulator
data        - historical market data providers
storage     - persistence backends, storage layout and data access
workspace   - workspace, configuration, secrets and logging

indicator   - custom technical & quantitative indicators
domain      - pure market and trading models, commands and events
```

# Dependency rules

## Упрощенная иерархия зависимостей

```text
avin
↓
api / app / cli
↓
tool
↓
engine
↓
context
↓
service
↓
workspace / storage / data / gateway
↓
indicator
↓
domain
```

## Допустимые направления зависимостей

```text
avin        -> api

api         -> domain, indicator, context, tool
app         -> domain, indicator, context, tool
cli         -> domain, context, tool

tool        -> domain, indicator, context, gateway, engine
engine      -> domain, indicator, context, gateway

context     -> workspace, service

service     -> domain, indicator, workspace, storage, data

gateway     -> domain
data        -> domain
storage     -> domain
workspace   -> domain

indicator   -> domain
domain      ->
```

# Flows

## Historical data

Принципиальная схема:

```text
external historical market data, provider specific format
    ↓
data provider -> normalization to AVIN domain objects
    ↓
service -> codec -> .parquet raw data
    ↓
storage
    ↓
service -> codec -> AVIN domain objects
    ↓
public user API / GUI / CLI
```

## Asset

Принципиальная схема:

```text
InstrumentId                - identity (Exchange + Category + Ticker)
    ↓
InstrumentInfo              - reference data
    ↓
Share / Future / Bond / ... - concrete types, runtime container for loaded data
    ↓
Asset                       - wrapper for all tradable instrument kind
```


# Архитектура AVIN


┌─────────────────────────────────────────────────────────┐
│  Слой 6: Entrypoints / Presentation (Точки входа)       │
│  avin/api/      (высокоуровневый фасад с дефолтами)     │
│  avin/app/      (модульные оконные приложения + виджеты)│
│  avin/cli/      (консольный интерфейс на click)         │
│  * Никто из внутренних слоёв не импортирует этот слой    │
└───────────────────────────┬─────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────┐
│  Слой 5: Tools (Прикладные инструменты / Actors)        │
│  avin/tool/     (Terminal, Trader, Backtester,          │
│                  Analytics, PatternSearch)              │
│  * Управляют своим event loop'ом и очередями событий    │
└───────────────────────────┬─────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────┐
│  Слой 4: Engines (Stateful-движки торговой сессии)      │
│  avin/engine/   (ExecutionEngine, MarketDataEngine)     │
│  * Держат живой стейт в памяти (Account, Chart, Assets) │
│  * Склеивают историю из Service и поток из Gateway      │
└─────────────────────┬─────────────────┬─────────────────┘
                      ▼                 ▼
┌───────────────────────────────┐ ┌───────────────────────┐
│  Слой 3A: Services & Context  │ │ Слой 3B: Gateways     │
│  avin/service/                │ │ avin/gateway/         │
│  avin/context.py              │ │ (Bybit, TBank, Sim)   │
│  * Оркестрация данных/БД      │ │ * Протоколы и адаптеры│
│  * DI-контейнер Context       │ │   внешних площадок    │
└───────────────┬───────────────┘ └───────────┬───────────┘
                ▼                             │
┌───────────────────────────────┐             │
│  Слой 2: Storage & Workspace  │             │
│  avin/storage/  (Parquet/DB)  │             │
│  avin/workspace/(Configs,Log) │             │
└───────────────┬───────────────┘             │
                ▼                             ▼
┌─────────────────────────────────────────────────────────┐
│  Слой 1: Domain (Ядро предметной области)               │
│  avin/domain/   (Asset, Bar, Chart, Order, Position,    │
│                  Command, Event, Time, Venue)           │
│  * 0 зависимостей от других слоёв avin                 │
└─────────────────────────────────────────────────────────┘


## Слои системы (снизу вверх)

### 1. `avin/domain` — Доменное ядро
Чистые бизнес-сущности, типы данных и правила предметной области.
* **Содержит:** инструменты (`InstrumentId`, `Venue`), рыночные данные (`Bar`, `Chart`, `Asset`), торговые сущности (`Account`, `Position`, `Order`), время (`Time`, `TimeFrame`), DTO команд (`domain/command`) и событий (`domain/event`).
* **Зависимости:** только стандартная библиотека Python (и базовые типы вроде `polars` при необходимости). Никаких импортов из других пакетов `avin`.

### 2. `avin/workspace` и `avin/storage` — Инфраструктура и хранение
Управление окружением пользователя и персистентностью данных.
* **`workspace`:** конфигурация (`avin.toml`), секреты (`secret.toml`), структура рабочих директорий, инициализация логирования (`log.py`).
* **`storage`:** чтение и запись исторических котировок, кэша инструментов и пользовательских данных (вотчлисты, настройки).
* **Зависимости:** `domain`.

### 3. `avin/service` и `avin/gateway` — Внешние границы и оркестрация
* **`service`:** stateless-сервисы для работы с данными, инструментами и вотчлистами (`DataService`, `InstrumentService`, `WatchlistService`), объединённые в фасад `Service`.
* **`gateway`:** абстрактные протоколы (`MarketDataGateway`, `ExecutionGateway`), фабрика подключений по `Venue` и конкретные адаптеры бирж/брокеров (`bybit`, `tbank`), а также эмулятор для бэктеста.
* **Зависимости:** `domain`, `storage`, `workspace`. (`service` и `gateway` не зависят друг от друга).

### 4. `avin/context.py` — Контейнер зависимостей (DI)
Точка сборки базовых ресурсов приложения (`Workspace` + `Service`). Позволяет передавать окружение в инструменты и API без глобальных переменных.
* **Зависимости:** `workspace`, `service`.

### 5. `avin/engine` — Движки торговой сессии (Stateful)
Прослойка, управляющая живым состоянием торговой сессии в памяти.
* **`MarketDataEngine`:** управляет кэшем активных `Asset` и `Chart`, склеивает историю с диска (`Service`) с лайв-потоком (`MarketDataGateway`), контролирует подписки.
* **`ExecutionEngine`:** синхронизирует состояние `Account`, ордеров и позиций с брокером (`ExecutionGateway`), транслирует `OrderCommand` и применяет `OrderEvent`.
* **Зависимости:** `domain`, `service`, `gateway`.

### 6. `avin/tool` — Прикладные инструменты трейдера (Runtimes / Actors)
Высокоуровневые сценарии и самостоятельные акторы, управляющие своим циклом событий (`asyncio`):
* **`terminal`:** интерактивный торговый терминал (Model в концепции MVU/Elm). Изолирован от GUI: принимает команды и отдаёт события состояния.
* **`trader`:** движок автоматической торговли по алгоритмам/стратегиям.
* **`backtester`:** симулятор торговли на исторических данных (использует те же `Engine` и стратегии, но с виртуальным временем и симулированным гейтвеем).
* **`analytics` / `search`:** инструменты исследования рынка и поиска паттернов.
* **Зависимости:** `domain`, `context`, `service`, `gateway`, `engine`.

### 7. `avin/api`, `avin/cli`, `avin/gui` — Точки входа и представление
Внешние интерфейсы платформы. Ни один внутренний модуль не может импортировать этот слой.
* **`api`:** тонкие, удобные фасады с дефолтными настройками для пользовательских скриптов и Jupyter. Реэкспортируются в `avin/__init__.py`.
* **`cli`:** интерфейс командной строки (`click`).
* **`gui`:** модульный графический интерфейс (`PyQt6` / `GTK`). Состоит из общих виджетов и отдельных оконных приложений под конкретные инструменты (`tool`). Общается с `tool` исключительно через доменные команды и события.
* **Зависимости:** все нижележащие слои (преимущественно `domain`, `context`, `tool`, `api`).



# Краткая шпаргалка по границам и ответственности

• avin/api/: тонкие обертки с дефолтами для пользовательских скриптов и исследований; реэкспортируются в avin/__init__.py.
• avin/app/: оконные приложения (app/terminal/, app/backtester/) и переиспользуемые виджеты (app/widgets/). Поднимают Context, связывают GUI-фреймворк с asyncio-потоком инструмента (tool) и общаются с ним через команды и события.
• avin/cli/: консольные команды (click) для управления данными, запуска ботов, терминала или утилитарных задач с прямым выводом логов в терминал.
• avin/tool/: прикладные инструменты (Terminal, Trader, Backtester, Analytics). Работают как независимые акторы со своим циклом событий, не знают о существовании GUI или CLI.
• avin/engine/: MarketDataEngine и ExecutionEngine — stateful-прослойка торговой сессии. Инкапсулируют работу с Account, Chart и подписками, объединяя данные с диска (Service) и реалтайм (Gateway).
• avin/service/ и avin/context.py: stateless-оркестрация хранения и каталогов (Service) и DI-контейнер (Context), связывающий Workspace и Service (папка runtime/ удаляется).
• avin/gateway/: протоколы и адаптеры бирж/брокеров (Bybit, TBank, симулятор для бэктеста), резолвятся по доменному Venue.
• avin/storage/ и avin/workspace/: чтение/запись данных на диск, конфиги, секреты и настройка логирования (workspace/log.py).
• avin/domain/: чистые модели, инварианты, команды и события без внешних зависимостей от инфраструктуры.

# рекомендации
1. Перенести avin/runtime/context.py -> avin/context.py (или avin/service/context.py) и удалить пустую папку avin/runtime/.
2. Оставить log.py в avin/workspace/log.py — он там на своём месте.
3. Оставить avin/engine/ на своём уровне, но перевести его методы на доменные команды (SubscribeBars, UnsubscribeBars) и убрать молчаливые return при рассинхронах (заменить на логирование + переподписку/синхронизацию).
4. В Terminal принимать ctx: Context и venue: Venue, а наружу выставить очереди команд/событий вместо колбэка on_event.
1. Перенести avin/runtime/context.py -> avin/context.py (или avin/service/context.py) и удалить пустую папку avin/runtime/.
2. Оставить log.py в avin/workspace/log.py — он там на своём месте.
3. Оставить avin/engine/ на своём уровне, но перевести его методы на доменные команды (SubscribeBars, UnsubscribeBars) и убрать молчаливые return при рассинхронах (заменить на логирование + переподписку/синхронизацию).
4. В Terminal принимать ctx: Context и venue: Venue, а наружу выставить очереди команд/событий вместо колбэка on_event.
