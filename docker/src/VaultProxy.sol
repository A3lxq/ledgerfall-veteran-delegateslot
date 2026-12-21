// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/// @title RateLibrary
/// @notice The exchange-rate logic VaultProxy delegatecalls into. In
/// isolation this contract is harmless -- it only ever touches its own
/// slot 0.
contract RateLibrary {
    uint256 public exchangeRate; // slot 0

    function setRate(uint256 _rate) public {
        exchangeRate = _rate;
    }
}

/// @title VaultProxy
/// @notice A delegatecall proxy whose storage layout does NOT match the
/// library it delegates to. `delegatecall` runs the library's code in the
/// PROXY's storage context -- so when RateLibrary.setRate writes what it
/// believes is "its own slot 0", it's actually overwriting whatever sits
/// at VaultProxy's slot 0: `rateLibrary` itself. Point that pointer at an
/// attacker-controlled contract with a matching-shaped `setRate`, and the
/// next call can land on any slot the attacker's library chooses to write,
/// including `owner`.
contract VaultProxy {
    address public rateLibrary;    // slot 0
    address public backupLibrary;  // slot 1
    address public owner;          // slot 2
    uint256 public exchangeRate;   // slot 3

    constructor(address _lib) payable {
        rateLibrary = _lib;
        backupLibrary = _lib;
        owner = msg.sender;
    }

    function setRate(uint256 _rate) public {
        (bool ok, ) = rateLibrary.delegatecall(abi.encodeWithSignature("setRate(uint256)", _rate));
        require(ok, "delegatecall failed");
    }

    function isSolved(address player) public view returns (bool) {
        return owner == player;
    }
}
