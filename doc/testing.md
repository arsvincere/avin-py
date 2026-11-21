# General

* AVIN использует `pytest`.
* Обычные unit-tests должны быть deterministic и не зависеть от network, external API или environment конкретной developer machine.
* Tests проверяют meaningful observable behavior, а не детали implementation.
* Tests по возможности используют real AVIN components и explicit test data. Дополнительная test machinery используется только когда она действительно упрощает test.

# Python tests

* Exhaustive correctness.
* All variants, all branches, edge cases.
