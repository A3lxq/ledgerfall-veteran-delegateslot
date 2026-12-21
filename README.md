# Ledgerfall Labs -- VaultProxy

![banner](banner.jpeg)

**Difficulty: Veteran tier.** Fourth box of **Ledgerfall**, a new
8-tier blockchain/smart-contract security game -- a separate ladder
from [The Halcyon Protocol](https://github.com/A3lxq?tab=repositories&q=synnefo-)
series.

This box: a local Anvil (Foundry) devnet running `VaultProxy.sol` and
`RateLibrary.sol`. The proxy's storage layout doesn't match the
library it delegatecalls into -- use the original library to redirect
`rateLibrary` at a contract of your own with a matching function
signature, then use that contract to overwrite `owner` directly. 10
real flags, no decoys.

> "`delegatecall` doesn't just borrow a library's code -- it runs that
> code against the caller's own storage, slot for slot." — see
> [`STORY.md`](STORY.md) for the full case file.

## Running it

This box is built and provisioned per-team by
[ctf-orchestrator](https://github.com/A3lxq/CTF-orchestrator) (Docker
backend) -- this repo holds the box's own source, which the
orchestrator pulls in as a git submodule under its own
`boxes-src/ledgerfall-veteran-delegateslot/`.

To build and run it standalone for testing (from this repo's root):
```bash
docker build -t ctf-boxes/ledgerfall-veteran-delegateslot:latest -f docker/Dockerfile .
docker run -d -e CTF_SECRET=<any-string> \
    -p 8545:8545 -p 8547:8547 -p 2222:22 \
    ctf-boxes/ledgerfall-veteran-delegateslot:latest
```

Then point any `web3.py`/Foundry client at `http://<host>:8545`, and
`curl http://<host>:8547/` for the banner (both contracts' addresses,
ABI, source, and a set of pre-funded dev accounts to use as your own
wallet) and `curl http://<host>:8547/flags` for live flag status.

## More

- [`STORY.md`](STORY.md) — the in-universe case file
