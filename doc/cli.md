# CLI commands

```bash
avin instruments cache
avin instruments cache --provider tbank

avin instruments delete
avin instruments delete --provider tbank

avin instruments info
avin instruments info --provider tbank

avin instruments list --provider tbank --exchange moex --category share

avin instruments prune

avin data info
avin data info --provider bybit

avin data download --provider bybit --instrument bybit.perpetual.btcusdt --data bar_1m --year 2024

avin data delete
avin data delete --provider tbank
avin data delete --provider tbank --instrument moex.share.sber
avin data delete --provider tbank --instrument moex.share.sber --data bar_1m
avin data delete --provider tbank --instrument moex.share.sber --data bar_1m --year 2025

# Работают по декларативному data.toml:

avin data sync --status
avin data sync
avin data sync --force
avin data sync --force --provider tbank
avin data sync --force --provider tbank --instrument moex.share.sber
avin data sync --force --provider tbank --instrument moex.share.sber --data bar_1m
avin data sync --force --provider tbank --instrument moex.share.sber --data bar_1m --year 2025

avin data prune
```
