# Architecture - Actor Model
CSP (Communicating Sequential Processes), совмещенная с CQRS - разделение на входящие команды Intent (domain/command) и исходящие события Event (domain/event).

Intent: намерение  // Command
    - перевод raw gui events в язык предметной области
    - пассивный контейнер данных

Model: состояние и движок его производства // Terminal
    - source of thruth
    - обработка входящих Intent
    - принимать фоновые события из внешнего мира (тики, бары)
    - гарантировать консистентность

View: представление // Widgets
    - слушать физический ввод
    - отрисовывать стейт
    - никогда не решает, можно ли выставить ордер, не фильтрует данные
      и не хранит их. Если ордер успешно передвинулся на бирже, Model
      пришлет новый State с новой ценой ордера, и только тогда View
      зафиксирует его на новом месте

Persenter:
    - знает и про стейт и про гуи
    - принимает Intent, передает на обработку в Model
    - применяет обновленный стейт Model к View

-----------------------------------------------------------------------------

Terminal - actor, ядро утилиты avin/tool/terminal

• Terminal (Актор / Ядро утилиты, avin/tool/terminal):
    • Хранит стейт приложения, очереди событий, стримы данных и тп.
    • Шлет в гуи *Event (BarUpdEvent, WatchlistChanged, ...)
    • Вход (inbox): Очередь Intent (намерения пользователя (domain/command)).
    • Вход (внутренний): Поток событий от движков (MarketDataEngine, ExecutionEngine).
    • Внутри: Однопоточный конечный автомат. Он единственный владеет и мутирует состояние (TerminalState), поэтому внутри Terminal вообще не нужны блокировки (mutex/lock) — он сам себе хозяин.
    • Выход (outbox): Очередь TerminalEvent (чистые DTO о фактах: ChartChanged, ChartUpdBar, ChartNewBar, OrderPosted, OrderFilled, ...).

• Presenter (Диспетчер отображения в avin/ui/):
    • Слушает terminal.outbox. Видит ChartChanged -> вызывает chart_widget.set(...). Видит WatchlistChanged -> вызывает watchlist_widget.set(...).

• MainWindow (Контейнер композиции):
    • Просто создает экран, расставляет виджеты и пробрасывает Intent от дочерних виджетов в terminal.inbox. В нем самом нет бизнес-логики.
