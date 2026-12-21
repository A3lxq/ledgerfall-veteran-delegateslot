# Case File 4: VaultProxy

Ledgerfall Labs built an upgradeable exchange-rate feed the way a lot
of teams do: a thin proxy that delegates its rate-setting call to a
separate library contract, so the rate logic can be swapped out later
without redeploying the vault itself. Nobody on the team thought hard
about what "the same storage slots" actually has to mean across two
different contracts.

`delegatecall` doesn't just borrow a library's code -- it runs that
code against the CALLER's storage, slot for slot, by position. The
library's own `exchangeRate` lives at its slot 0. The proxy's slot 0
is `rateLibrary` itself: the address the proxy trusts to tell it what
to do next. Wren Castellano doesn't need to find a bug in the library.
The library is fine. The bug is that nobody checked the two contracts
agree on what slot 0 even means.
