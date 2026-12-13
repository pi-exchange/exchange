# Лабораторная № 5. Архитектура операции перевода

Схема показывает текущий путь US-4 и места будущего изменения CR-1. Пунктир и пометка «будущее» не означают реализованную функцию.

![Архитектура перевода](architecture/transfer-change.png)

[Исходник PlantUML](architecture/transfer-change.puml). Рендер: `java -jar plantuml.jar -charset UTF-8 -tpng docs/architecture/transfer-change.puml`.

| Компонент | Реальный код | Роль и последствия CR-1 |
| --- | --- | --- |
| Форма Transfer | [Assets.tsx](../web/src/Assets.tsx), submit | Собирает запрос; будущее поле заметки |
| Повтор команды | [hooks.ts](../web/src/hooks.ts), useCommand | Сохраняет ключ и тело при неизвестном исходе; заметка войдёт в сохраняемое тело |
| Публичный API | [Program.cs](../src/Novcic.Api/Program.cs), Proxy/UserId | Авторизация, проверенный пользователь, передача ключа; нового маршрута не требуется |
| Matching | [Program.cs](../src/Novcic.Matching/Program.cs), /transfer/{user} и /ledger/{user} | Вызов Command; выдачу истории потребуется дополнить заметкой |
| Доменная команда | [TradingService.cs](../src/Novcic.Core/TradingService.cs), Command/Transfer/Move | fingerprint, транзакция, блокировка, проверка квитанции, перенос денег; добавить запись заметки в ту же транзакцию |
| Модель | [Models.cs](../src/Novcic.Core/Models.cs), TransferRequest/Wallet/Receipt/LedgerEntry/JournalLine | Будущее nullable-поле DTO с совместимой сериализацией и отдельная TransferNotes; потребуется миграция |

Это локальная карта функции для CR-1. Отдельной карты функций ЛР1 в имеющемся репозитории не найдено; отсутствующий документ не выдаётся за выполненную работу. Основание: исходники и [диаграмма последовательности ЛР2](diagrams/transfer-sequence.puml).

Текущая атомарность обеспечивается транзакцией в Command: остатки, Ledger, Journal и Receipt фиксируются вместе. Идентификатор пользователя приходит из авторизации. Успешная квитанция возвращается до повторного выполнения Transfer. Общая advisory-блокировка упрощает согласованность ценой параллельности; CR-1 не требует менять эту модель.
