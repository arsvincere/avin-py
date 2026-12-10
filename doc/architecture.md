# Ideas
data -> gateway, и сделать асинхронный интерфейс, и отдельный протокол DataProvider
    и тогда весь маппинг будет в одном месте и не будет этой кривой границы между
    гейтом и дата провайдером.

# AVIN Architecture

```text
avin        - public package interface (only re-exports)

app         - modular GUI applications and shared widgets
cli         - main CLI entry point

system      - autonomous headless subsystems: terminal, trader, tester, scanner etc

sdk         - high-level library building blocks with defaults and DI context
runtime     - stateful execution core: session state, data & execution engines
service     - stateless internal operations and storage orchestration

gateway     - broker and crypto exchange adapters
data        - historical market data providers
storage     - persistence backends, storage layout and data access
workspace   - workspace, configuration, secrets and logging

indicator   - custom technical & quantitative indicators
domain      - pure market and trading models, commands and events
core        - foundational primitives: message bus, data structures, math, formatting
```

# Dependency rules

## Simplified hierarchy

```text
avin
↓
app / cli
↓
system
↓
runtime
↓
sdk
↓
service
↓
workspace / storage / data / gateway
↓
indicator
↓
domain
↓
core
```

## Permissible dependency directions

```text
avin        -> any

app         -> core domain indicator sdk system
cli         -> core domain sdk system

system      -> core domain indicator gateway runtime sdk
runtime     -> core domain indicator gateway sdk
sdk         -> core domain indicator service
service     -> core domain indicator workspace storage data

gateway     -> core domain
data        -> core domain
storage     -> core domain
workspace   -> core domain

indicator   -> core domain
domain      -> core
core        ->
```

# Asset

```text
InstrumentId                - identity (Exchange + Category + Ticker)
    ↓
InstrumentInfo              - reference data
    ↓
Share Perpetual Spot ...    - concrete types, mutable runtime container for loaded data
    ↓
AnyAsset                    - union for all tradable instrument kind
```
