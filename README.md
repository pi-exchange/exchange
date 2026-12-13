# Pi Exchange — учебный проект

Лабораторная № 5 (вариант 1Б): [CR-1 и анализ](docs/02-validation.md), [архитектура](docs/03-architecture.md), [протокол FR-1–FR-8](docs/04-testing.md). Комментарий к переводу предложен для следующей версии, не реализован. Воспроизводимый API-прогон: `python scripts/check-release.py` после запуска отдельного стенда по протоколу.

Однократная копия [Novčić Exchange](https://github.com/novcic/novcic-exchange) на основе коммита `c29c46ab33c303b4c31a6bc0e22dfb5221274d63`. История сохранена в `master`; основная ветка этой копии — `main`. Лабораторная № 2 слита через [PR #1](https://github.com/pi-exchange/exchange/pull/1) и отмечена тегом `lab-2`; лабораторная № 3 готовится в `lab-3`.

Документ версии 1.0: [описание проекта и требования](docs/01-requirements.md). Модели: [исходники PlantUML и PNG](docs/diagrams/README.md). История документа: [CHANGELOG](CHANGELOG.md). Проверка: `python scripts/check-lab2.py`.

Лабораторная № 3: [контракт перевода между счетами](docs/interface-contract.md) — `POST /api/transfer`, US-4 / FR-4. Документ содержит параметры, условия вызова, успешный ответ, характерную ошибку и два примера HTTP / PowerShell. Он описывает существующую реализацию; проверка машинного API-контракта: `python scripts/check-contract.py`.

Команда: Кушнаренко Н.В. (`kolya5544`, backend), Федоров Арсений (`Fedoroff05`, БД), Андрей Самохвалов (`Dronicsam`, frontend). Реальное участие фиксируется коммитами и ревью. Версия документа не означает завершённый PR: перед слиянием требуются содержательные комментарии и approve обоих ревьюеров.

## Лабораторная № 4: автоматические проверки

Тесты [TransferContractTests](tests/Novcic.Tests/TransferContractTests.cs) проверяют существующий модуль перевода по US-4 / FR-4 и примерам [контракта лабораторной № 3](https://github.com/pi-exchange/exchange/blob/lab-3/docs/interface-contract.md). Работы готовятся независимо; PR лабораторной № 4 следует сливать после лабораторной № 3.

Проверяем `TradingService.Command` и `Transfer` с настоящей PostgreSQL: 25 USDT дают остатки 475/125; попытка перевести 600 USDT оставляет исходные 500/100 и не создаёт проводок; повтор успешной команды не списывает деньги второй раз. Это интеграционные тесты модуля, не HTTP-тесты: маршрутизация, Bearer-авторизация и HTTP-коды не проверяются. Каждый тест заново создаёт свою фикстуру, внешние сервисы рынка и блокчейна не вызываются.

Нужны .NET SDK 10 (версия и roll-forward заданы в `global.json`) и запущенный Docker Desktop с Linux containers. Зависимости устанавливает `dotnet restore`; системную PostgreSQL устанавливать не требуется. Команды выполняются в PowerShell из корня этой копии репозитория.

Создайте отдельный временный контейнер. Он не подключает существующие тома, выбирает свободный порт только на localhost, а его пароль используется исключительно для одноразовых тестовых данных:

```powershell
docker run --detach --name pi-exchange-lab4-tests --label pi-exchange.lab=4 --publish 127.0.0.1::5432 --env POSTGRES_USER=lab4 --env POSTGRES_PASSWORD=lab4-test-only --env POSTGRES_DB=pi_exchange_lab4_tests postgres:17-alpine
if ($LASTEXITCODE -ne 0) { throw 'Test container was not created; inspect the Docker error before continuing.' }
$dbReady = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    docker exec pi-exchange-lab4-tests pg_isready -U lab4 -d pi_exchange_lab4_tests
    if ($LASTEXITCODE -eq 0) { $dbReady = $true; break }
    Start-Sleep -Seconds 1
}
if (-not $dbReady) { throw 'Test PostgreSQL did not become ready.' }
$dbEndpoint = docker port pi-exchange-lab4-tests 5432/tcp
if ($LASTEXITCODE -ne 0 -or $dbEndpoint -notmatch '^127\.0\.0\.1:(\d+)$') { throw 'Unexpected test database endpoint.' }
$dbPort = $Matches[1]
$env:TEST_DB = "Host=127.0.0.1;Port=$dbPort;Database=pi_exchange_lab4_tests;Username=lab4;Password=lab4-test-only"
```

Установка зависимостей, дополнительная проверка сборки и запуск трёх тестов:

```powershell
dotnet restore tests/Novcic.Tests/Novcic.Tests.csproj
if ($LASTEXITCODE -ne 0) { throw 'Restore failed.' }
dotnet build tests/Novcic.Tests/Novcic.Tests.csproj --configuration Release --no-restore
if ($LASTEXITCODE -ne 0) { throw 'Build failed.' }
dotnet test tests/Novcic.Tests/Novcic.Tests.csproj --configuration Release --no-build --filter FullyQualifiedName~TransferContractTests --logger 'trx;LogFileName=transfer-contract.trx' --results-directory artifacts/lab4
if ($LASTEXITCODE -ne 0) { throw 'Transfer tests failed; inspect artifacts/lab4/transfer-contract.trx.' }
```

Ожидается **3 passed, 0 failed, 0 skipped**. `TEST_DB` обязателен; перед пересозданием БД фикстура проверяет точное имя `pi_exchange_lab4_tests`. Используйте указанный фильтр: остальной унаследованный набор тестов не входит в эту лабораторную. Для повторного запуска тестов на том же контейнере достаточно последнего блока; новый `docker run` не нужен.

После проверки удалите только созданный тестовый контейнер и его временные тома:

```powershell
docker rm --force --volumes pi-exchange-lab4-tests
Remove-Item Env:TEST_DB -ErrorAction SilentlyContinue
```

[Workflow лабораторной № 4](.github/workflows/lab-4.yml) запускается при открытии PR в `main`, добавлении коммитов и повторном открытии. Он готовит .NET и отдельную PostgreSQL, восстанавливает зависимости, собирает проект и запускает те же три теста. Отчёт TRX сохраняется в артефакт `lab4-test-results`, в том числе при падении. Ссылки на намеренно красный и исправленный зелёный прогоны публикуются в описании PR; до успешного прогона и реальных ревью слияние не выполняется.

<!-- lab2-status:start -->
## ?????? ??????????

| ????? | ???????????? | ????????? | ????????? |
| --- | --- | --- | --- |
| FR-1 | Гость может зарегистрировать учётную запись и войти в неё. | обязательно в этом семестре | уже есть |
| FR-2 | Гость может просматривать стакан и последние сделки выбранного инструмента. | обязательно в этом семестре | уже есть |
| FR-3 | Пользователь может просматривать доступные и заблокированные остатки своих активов на обоих счетах. | обязательно в этом семестре | уже есть |
| FR-4 | Пользователь может переводить доступные средства между своими счетами Funding и Unified Trading. | обязательно в этом семестре | уже есть |
| FR-5 | Пользователь может размещать лимитные и рыночные заявки на покупку или продажу BTC за USDT. | обязательно в этом семестре | уже есть |
| FR-6 | Пользователь может отменять неисполненный остаток своей активной заявки. | обязательно в этом семестре | уже есть |
| FR-7 | Пользователь может просматривать последние движения средств по своим счетам. | обязательно в этом семестре | уже есть |
| FR-8 | Поставщик ликвидности может вносить BTC и/или USDT из выбранного счёта в очередь пула и отменять ожидающий взнос. | обязательно в этом семестре | уже есть |
| FR-9 | Пользователь может выгружать историю своих сделок за выбранный период в CSV. | желательно | нужно сделать |
| FR-10 | Гость может восстановить доступ к своей учётной записи по ссылке из письма. | желательно | нужно сделать |
<!-- lab2-status:end -->

## Исходное приложение и запуск

Digital-asset exchange with a React terminal, ASP.NET Core API, a separate matching authority and custody worker, PostgreSQL accounting, and a persistent local Ethereum network.

This repository is the isolated educational copy `pi-exchange/exchange`. Run documentation checks from this repository's root. The [upstream API documentation](https://novcic.github.io/docs/) is a separate project and is not modified by this laboratory. The inherited interface follows [BRANDING.md](BRANDING.md).

Lab 2 changes documentation only. Use `python scripts/check-contract.py` to confirm the public contract stays unchanged; do not run the inherited sibling-document synchronization script against Novcic. Default derivative AMM depth is five levels per side, controlled by `Amm:DerivativeLevels` (1–20); the levels divide the existing collateral budget.

**Isolation:** the runtime instructions below are inherited from upstream. Their Docker project names, volumes and ports are unchanged. Do not run setup, reset or deployment on a host containing the original Novcic stack; use a separate disposable environment for runtime acceptance. No runtime launch is needed for this documentation laboratory.

## Run the expanded exchange

Requirements: Docker with its Linux engine running, Node.js 22+, and .NET 10 SDK for backend development/tests.

```sh
npm ci --prefix chain
node chain/setup.mjs
```

Open **http://127.0.0.1:8081**. Register, open **Assets → Deposit**, and copy the Funding address. Fund it with local tokens:

```sh
node chain/setup.mjs fund YOUR_DEPOSIT_ADDRESS BTC 1
node chain/setup.mjs fund YOUR_DEPOSIT_ADDRESS USDT 50000
```

The funding helper queues a real ERC-20 transfer through the custody nonce allocator. Deposits credit Funding after three confirmations. Transfer funds to Unified Trading to trade or invest. Create another account to provide opposing orders; the exchange never fabricates liquidity.

The setup script verifies the existing chain identity and contracts on every run and reuses them. Deployment metadata lives in ignored `chain/state/deployment.json`; generated secrets live only in ignored `.env.next`. PostgreSQL uses loopback port 54330 and Ethereum RPC uses 8545. `novcic-next` owns separate database and chain volumes. The original `novcic` stack on port 8080 is preserved; do not rebuild it against the expanded schema.

```sh
docker compose --env-file .env.next -f compose.next.yaml -p novcic-next ps
docker compose --env-file .env.next -f compose.next.yaml -p novcic-next logs --tail 100 matching custody
docker compose --env-file .env.next -f compose.next.yaml -p novcic-next stop
```

Only an explicit reset creates a new chain generation and clears the expanded database:

```sh
node chain/setup.mjs reset --confirm-reset-next
```

Anvil runs as its unprivileged user, pinned to a tested image digest. A one-shot storage initializer grants that user access to the chain volume. Current account state, block history and transaction receipts are saved every second; SIGINT requests a final dump on shutdown. Historical **EVM state snapshots** are disabled with the bare `--prune-history` flag: saving thousands of full snapshots caused excessive memory use. This does not remove block/receipt history, but historical `eth_call` state is unavailable. The node has a 2 GiB memory/swap ceiling, automatic restart and an RPC health check; custody waits for a healthy RPC on startup. Setup fails if the state file is absent or unwritable. Back up the database, chain volume, and the existing protected configuration together for operational recovery. Changing flags does not remove snapshots already embedded in an older state file: preserve a backup and validate a compacted copy before migration. Never reset the chain or bypass custody quarantine to recover from memory exhaustion.

Setup records `CHAIN_GENESIS_TIMESTAMP` in the local environment and `genesisTimestamp` in the deployment manifest. Restarts reuse that timestamp to prevent duplicate genesis headers. The startup wrapper starts with mining disabled, sets the next block time to at least the current UTC time and later than the saved head, then enables one-second mining and readiness. Older deployments need their original genesis timestamp verified before adding this setting; setup refuses a mismatched genesis. `node chain/verify-memory.mjs` checks 20,000 blocks and two restarts inside an isolated 512 MiB container, including token balances, genesis, receipts, logs and clock continuity. It never mounts exchange data volumes or joins the exchange network.

## Products and account experience

- **Assets:** Funding/Unified Trading tabs, index-valued equity including derivative P&L, separate wallet/transferable balances, search/hide-zero controls, contextual Trade/Deposit/Withdraw/Transfer actions, and a separate transfer dialog. Transfer Max respects margin requirements. On-chain activity and accounting entries have separate views.
- **Trading:** instrument-specific charts, price/time-priority order books, limit/market orders, partial fills, self-trade prevention, order/trade history, positions, and reduce-only closes. Spot, BTC perpetual, weekly/monthly expiry futures, and European call/put options share the terminal.
- **Cross margin:** Unified Trading USDT at 100% and BTC at 90%; Funding is excluded. Account IMR/MMR use the collateral-adjusted margin balance; new exposure must keep IMR at or below 100%, and liquidation starts at MMR 100%. Futures support 1–10× leverage and 0.5% maintenance margin. Covered calls reserve BTC and puts reserve their full strike value in USDT. Additional commitments cannot reuse that collateral.
- **Reference prices:** a local index combines Bybit BTC/USDT spot and perpetual midquotes, rejecting stale or divergent contributions. Derivative marks use recent local execution prices bounded to ±1% of the index. New derivative limit prices are bounded to ±10%. Risk-increasing actions stop when reference prices are older than five seconds.
- **Perpetual funding:** eight-hour boundaries, capped at ±0.05%. Funding uses position ownership at the boundary and a fully covered reference-price window; an incomplete window records a zero-rate interval rather than extrapolating a price.
- **Delivery:** weekly/monthly Friday 08:00 UTC expiry. Futures and European options settle once to the preceding 30-minute index TWAP. The TWAP uses elapsed time, not sample count; missing coverage or a gap over five seconds defers delivery.
- **Risk interventions:** cancel risk-increasing orders and attempt partial derivative reductions against actual resting liquidity. Uncollected realized obligations remain liabilities. Unencumbered BTC can be converted against actual spot bids within the collateral price guard. Profit withdrawals use only USDT actually collected in the clearing pool.
- **Earn and loans:** borrower-funded pools, variable APR `2% + 10% × utilization`, 90% supplier/10% reserve interest allocation, precise fractional-interest carry, queued redemptions, repayment, additional collateral, and actual-liquidity liquidation. Initial/warning/liquidation LTV is 60%/70%/80%. Losses beyond pool reserves reduce supplier NAV.
- **Liquidity:** BTC/USDT LP capital supplies funded spot CPMM and collateralized derivative CFMM orders in the actual books. Public books expose aggregated levels only; private orders remain private. Deposits accept either/both tokens and queue for equal-value conversion and share issuance. Withdrawals queue for a selected token and sufficient released collateral; they settle all at once at execution value, without a slippage cap. Pending requests can be cancelled; already executed conversions are not reversed. Requests may wait indefinitely for counterparties.
- **AMM risk and fees:** no borrowing/LP leverage, 1x futures collateral, covered options, 20% reserve buffer. 80% of execution fees accrue to LP share value and 20% to exchange revenue. Default fees are spot 0.10%, futures 0.055%, options 0.03% underlying notional capped at 7% of premium. Matching-service `Amm__SpotFee`, `Amm__FuturesFee`, `Amm__OptionFee`, `Amm__OptionPremiumCap`, and `Amm__LpShare` configure decimal fractions. Rates are validated at startup.
- **Options workspace:** expiry navigation and a calls/strikes/puts chain with depth, marks, IV, delta, and private positions. Decimal Black-Scholes uses zero carry and live Bybit IV interpolated within supported strikes/expiries; it does not extrapolate. Missing/stale IV pauses affected AMM quotes. This is our pricing model, not Bybit's proprietary strategy.
- **Recurring buys:** hourly/daily/weekly USDT budgets, persisted schedules, pause/resume and explicit run outcomes. Missed runs do not catch up, and buys use actual spot liquidity.
- **Portfolio:** wallet allocation, margin health, unsettled realized cash, capital committed to products, and risk-event history. Wallet USD estimates use the last local spot trade with USDT=$1; an unpriced BTC balance is explicitly excluded. Margin valuation uses the separate reference index.

Product terminology and account organization reference [Bybit's Unified Trading Account documentation](https://www.bybit.com/en/help-center/article/Introduction-to-Bybit-Unified-Trading-Account) and [liquidation rules](https://www.bybit.com/en/help-center/article/UTA-Trading-Rules-Liquidation-Process). Market data uses the official [V5 tickers endpoint](https://bybit-exchange.github.io/docs/v5/market/tickers). Novčić's product rules are specified above; they are not an assertion of identical Bybit behavior.

## Accounting and recovery

Monetary values use C# `decimal` and PostgreSQL `numeric(28,8)`. Position cost is stored exactly; average entry prices are informational `numeric(28,16)`. Sub-atomic interest carry uses `numeric(28,20)`. Ethereum token amounts use integer base units (BTC 8 decimals, USDT 6). JSON financial fields are decimal strings. Browser forms retain strings and use `decimal.js`; only chart coordinates convert to the plotting library's floating-point format.

Every financial command requires a UUID `Idempotency-Key`. The request fingerprint, original response, orders, fills, balances, journal entries, and revision commit in one database transaction under a PostgreSQL advisory lock. Identical retries return the original result; changing the payload rejects. Available/reserved movements are double-entry journaled and nonnegative balances are enforced. Versioned EF migrations preserve existing rows. The browser persists ambiguous requests in session storage so the original command can be reconciled after a reload.

Custody creates encrypted per-user deposit keys and scans only the configured token contracts. Deposit identifiers are unique by generation/transaction/log. A single custody lock serializes durable nonces for withdrawals, sweeps, gas funding, and local funding. Signed transaction bytes and their hash are stored before broadcast. Unknown outcomes retain the reservation and rebroadcast the same bytes. Only a confirmed success or revert completes/releases a withdrawal. A chain/checkpoint mismatch quarantines custody instead of crediting or paying on a different chain.

The clearing pool does not manufacture spendable USDT from a positive P&L entry. Outstanding profits can wait for realized obligations to be collected. Derivative reductions and loan liquidations can remain pending when actual order-book/pool liquidity is unavailable. The current reference feed uses two markets from one provider, and the global writer lock prioritizes atomic accounting over throughput. These are concrete operational boundaries of this implementation.

## Trading rules

The terminal's **Trading Rules** button opens `/trading-rules` in a separate tab. This public page covers collateral value ratios, margin/equity definitions, liquidation, index and mark prices, execution, fees, funding and expiry. Fee rates and order increments are read from the current exchange configuration.

## API and streams

JWT access tokens stay in browser memory. Rotating refresh tokens use HttpOnly/SameSite cookies and hashed database records. API keys are created/revoked through the signed-in browser, expire after 90 days, and have **Read** or **Trade** scopes. Their secret is shown once and stored encrypted. Neither scope permits withdrawals, internal transfers, investment commands, or key management.

| Endpoint | Purpose |
| --- | --- |
| `GET /api/market?instrument=BTCUSDT` | Consistent market snapshot with durable revision |
| `GET /api/candles?instrument=BTCUSDT&interval=1m` | Continuous local-trade candles |
| `GET /api/products`, `/api/network` | Instruments, reference prices, pools, supported chain/tokens |
| `GET /api/balances`, `/api/orders`, `/api/trades`, `/api/ledger` | Private balances and activity |
| `GET /api/portfolio`, `/api/custody/history` | Positions, margin, investments, chain activity |
| `POST /api/custody/address`, `/api/withdraw`, `/api/transfer` | Funding and wallet operations |
| `POST /api/orders`, `/api/orders/{id}/cancel`, `/api/cancel-all` | Order management |
| `POST /api/supply`, `/api/redeem`, `/api/borrow`, `/api/repay`, `/api/add-collateral` | Lending operations |
| `POST /api/add-liquidity`, `/api/remove-liquidity`, `/api/swap` | Pool operations |
| `POST /api/dca`, `/api/toggle-dca`, `/api/settle-cash` | Schedules and realized-cash settlement |
| `GET/POST /api/keys`, `POST /api/keys/{id}/revoke` | Interactive-session key management |

An order body is `{ "side":"Buy", "type":"Limit", "quantity":"0.01", "price":"77000.00", "instrument":"BTC-PERP", "leverage":"2", "reduceOnly":false }`. For market orders, price is null. Spot defaults to `BTCUSDT`. Internal perpetual ID `BTC-PERP` remains stable for compatibility; its public display symbol is `BTCUSDT`, scoped by product category.

Signed requests send `X-Api-Key`, `X-Api-Timestamp` (Unix milliseconds), `X-Api-Nonce` (unique UUID), and `X-Api-Signature` (hex HMAC-SHA256). The signed string joins these six fields with `\n`: timestamp, nonce, uppercase HTTP method, exact path/query including `/api`, idempotency key (empty for GET), and exact raw JSON body (empty for GET). Clock tolerance is 30 seconds; nonces cannot be replayed. Retry an uncertain write with a new nonce but the original idempotency key and body. See `scripts/api-example.mjs` for a signed balance request using environment variables.

SignalR `/hubs/market` emits `MarketChanged` objects containing a durable `revision` string. These are public invalidations, not order-book deltas. Fetch a fresh snapshot on reconnect, duplicate/out-of-order notifications, or gaps; never derive balances from public notifications. Private reads still require authentication.

## Verification

```sh
npm ci --prefix web
dotnet test tests/Novcic.Tests/Novcic.Tests.csproj
node chain/verify.mjs
node chain/platform-verify.mjs
node chain/recovery-verify.mjs
node chain/verify-memory.mjs
npm run test:e2e --prefix web
```

Backend tests require disposable databases ending in `_tests`; they cover conservation, atomic concurrency, replay, exact accounting, margin, lending, AMM, DCA, funding, delivery, liquidation, and migrations. `TEST_DB` and `PRODUCT_TEST_DB` override the loopback test connections. The browser suite creates fresh accounts and funds them through real local-chain transactions. Recovery verification pauses local mining temporarily and restarts only expanded-stack services, then restores one-second mining. Test results, temporary test credentials, screenshots, and measurements are ignored under `artifacts/`; see `IMPLEMENTATION.md` for verified results.

### Queued liquidity API

`POST /api/liquidity-deposit` takes `{ "btc":"0.01", "usdt":"0" }`; `POST /api/liquidity-withdraw` takes `{ "shares":"1", "asset":"USDT" }`; `POST /api/liquidity-cancel` takes `{ "id":"request-uuid" }`. All require authentication and an idempotency key. `/api/portfolio` includes the user's request history. Legacy immediate add/remove/swap endpoints return HTTP 410. Conversion and redemption execution shares the same locked ledger and matching transactions as trading.

`/api/market` exposes only `bids` and `asks` of `{price,quantity,total}`; `total` is cumulative base quantity from best price outward. No individual orders, owner IDs, queue positions, or counts are included. `/api/products` batches tickers and option analytics for pickers and chains. Pool actor identifiers are internal.
