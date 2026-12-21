#!/usr/bin/env python3
"""Ledgerfall flag/info service for ledgerfall-veteran-delegateslot."""
import json
import os
import re
import sys
import time

from flask import Flask, jsonify
from web3 import Web3

sys.path.insert(0, "/opt")
from generate_flags import flag_for  # noqa: E402

CTF_SECRET = os.environ["CTF_SECRET"]
RPC_URL = "http://127.0.0.1:8545"
ANVIL_LOG = "/opt/anvil.log"


def read_anvil_accounts():
    for _ in range(60):
        if os.path.exists(ANVIL_LOG):
            text = open(ANVIL_LOG).read()
            addrs = re.findall(r"\(\d+\)\s+(0x[0-9a-fA-F]{40})", text)
            keys = re.findall(r"\(\d+\)\s+(0x[0-9a-fA-F]{64})", text)
            if len(addrs) >= 10 and len(keys) >= 10:
                return list(zip(addrs[:10], keys[:10]))
        time.sleep(1)
    raise RuntimeError("never found 10 accounts + keys in anvil's log")


ACCOUNTS = read_anvil_accounts()
DEPLOYER = ACCOUNTS[0]
PLAYER_ACCOUNTS = ACCOUNTS[1:]
PLAYER_ADDRS = {Web3.to_checksum_address(a) for a, _ in PLAYER_ACCOUNTS}

ARTIFACT_DIR = "/opt/out/VaultProxy.sol"
SOURCE_PATH = "/opt/src/VaultProxy.sol"

app = Flask(__name__)
w3 = Web3(Web3.HTTPProvider(RPC_URL))
state = {}


def wait_for_anvil():
    for _ in range(60):
        try:
            if w3.is_connected():
                return
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError("anvil never came up")


def _load_artifact(name):
    with open(os.path.join(ARTIFACT_DIR, f"{name}.json")) as f:
        return json.load(f)


def _deploy(abi, bytecode, deployer_addr, nonce, constructor_args=(), value=0):
    Contract = w3.eth.contract(abi=abi, bytecode=bytecode)
    tx = Contract.constructor(*constructor_args).build_transaction({
        "from": deployer_addr,
        "nonce": nonce,
        "value": value,
        "gas": 3_000_000,
        "gasPrice": w3.to_wei(1, "gwei"),
    })
    signed = w3.eth.account.sign_transaction(tx, private_key=DEPLOYER[1])
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return receipt["contractAddress"]


def deploy():
    deployer_addr = Web3.to_checksum_address(DEPLOYER[0])
    nonce = w3.eth.get_transaction_count(deployer_addr)

    lib_artifact = _load_artifact("RateLibrary")
    lib_addr = _deploy(lib_artifact["abi"], lib_artifact["bytecode"]["object"], deployer_addr, nonce)
    nonce += 1

    proxy_artifact = _load_artifact("VaultProxy")
    proxy_addr = _deploy(
        proxy_artifact["abi"], proxy_artifact["bytecode"]["object"], deployer_addr, nonce,
        constructor_args=(lib_addr,), value=w3.to_wei(5, "ether"),
    )

    state["lib_address"] = lib_addr
    state["address"] = proxy_addr
    state["abi"] = proxy_artifact["abi"]
    state["contract"] = w3.eth.contract(address=proxy_addr, abi=proxy_artifact["abi"])
    print(f"[flagd] RateLibrary at {lib_addr}, VaultProxy at {proxy_addr}", flush=True)


def flag_n(n):
    return flag_for(n, CTF_SECRET)


@app.route("/")
def banner():
    with open(SOURCE_PATH) as f:
        source = f.read()
    accounts_txt = "\n".join(
        f"  [{i}] {addr}  (private key: {pk})" for i, (addr, pk) in enumerate(ACCOUNTS)
    )
    return (
        "== Ledgerfall Labs -- Case 4: VaultProxy ==\n\n"
        "RPC endpoint: this box's published RPC port, JSON-RPC / Anvil-compatible.\n"
        f"VaultProxy contract address: {state.get('address', '(deploying...)')}\n"
        f"Original RateLibrary address: {state.get('lib_address', '(deploying...)')}\n\n"
        "Dev accounts (fixed test mnemonic, no real value -- use any of [1]-[9] "
        "as your own wallet; [0] is reserved for the box's own deployer):\n"
        f"{accounts_txt}\n\n"
        "Contract source:\n"
        f"{source}\n\n"
        "Check GET /flags for your current progress.\n"
    ), 200, {"Content-Type": "text/plain"}


@app.route("/flags")
def flags():
    out = {}
    out["1"] = flag_n(1)
    out["2"] = flag_n(2)

    contract = state["contract"]
    current_lib = contract.functions.rateLibrary().call()
    original_lib = Web3.to_checksum_address(state["lib_address"])
    out["3"] = flag_n(3) if current_lib != original_lib else "locked -- redirect rateLibrary via the first delegatecall collision"

    current_owner = contract.functions.owner().call()
    deployer_addr = Web3.to_checksum_address(DEPLOYER[0])
    out["4"] = flag_n(4) if current_owner != deployer_addr else "locked -- owner hasn't moved yet"

    solved = any(current_owner == a for a in PLAYER_ADDRS)
    out["5"] = flag_n(5) if solved else "locked -- owner must land on one of your own accounts"

    return jsonify(out)


if __name__ == "__main__":
    wait_for_anvil()
    deploy()
    app.run(host="0.0.0.0", port=8547)
