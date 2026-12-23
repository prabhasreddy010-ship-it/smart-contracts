"""
Smart Contract Escrow System
A small educational blockchain prototype using Python's standard library.

Run:
    python main.py
    python main.py --no-tamper
    python main.py --difficulty 2
"""

import argparse
import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_DIFFICULTY = 3


class ContractError(Exception):
    """Raised when a smart-contract rule is violated."""


@dataclass
class EscrowContract:
    address: str
    buyer: str
    seller: str
    amount: int
    deadline: int
    balances: Dict[str, int]
    holding: int = 0
    state: str = "CREATED"

    def deposit(self, sender: str, value: int, height: int) -> None:
        if sender != self.buyer:
            raise ContractError("only the buyer can deposit")
        if self.state != "CREATED":
            raise ContractError("contract is already funded")
        if value != self.amount:
            raise ContractError("incorrect deposit amount")
        if self.balances.get(sender, 0) < value:
            raise ContractError("insufficient balance")
        self.balances[sender] -= value
        self.holding += value
        self.state = "FUNDED"

    def mark_delivered(self, sender: str, value: int, height: int) -> None:
        if sender != self.seller:
            raise ContractError("only the seller can confirm delivery")
        if self.state != "FUNDED":
            raise ContractError("contract is not funded")
        self.state = "DELIVERED"

    def release(self, sender: str, value: int, height: int) -> None:
        if sender != self.buyer:
            raise ContractError("only the buyer can release payment")
        if self.state != "DELIVERED":
            raise ContractError("goods not yet delivered")
        self.balances[self.seller] = self.balances.get(self.seller, 0) + self.holding
        self.holding = 0
        self.state = "COMPLETED"

    def refund(self, sender: str, value: int, height: int) -> None:
        if sender != self.buyer:
            raise ContractError("only the buyer can request refund")
        if self.state != "FUNDED":
            raise ContractError("refund not possible in this state")
        if height <= self.deadline:
            raise ContractError("deadline has not passed")
        self.balances[self.buyer] = self.balances.get(self.buyer, 0) + self.holding
        self.holding = 0
        self.state = "REFUNDED"


@dataclass
class Block:
    index: int
    transactions: List[Dict[str, Any]]
    previous_hash: str
    timestamp: float = field(default_factory=time.time)
    nonce: int = 0
    hash: str = ""

    def compute_hash(self) -> str:
        block_data = {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
        }
        encoded = json.dumps(block_data, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()

    def mine(self, difficulty: int = DEFAULT_DIFFICULTY) -> str:
        if difficulty < 0:
            raise ValueError("difficulty cannot be negative")
        target = "0" * difficulty
        self.hash = self.compute_hash()
        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.compute_hash()
        return self.hash


class SmartContractChain:
    PUBLIC_FUNCTIONS = {"deposit", "mark_delivered", "release", "refund"}

    def __init__(self, difficulty: int = DEFAULT_DIFFICULTY):
        self.difficulty = difficulty
        self.balances: Dict[str, int] = {"Alice": 100, "Bob": 20, "Mallory": 10}
        self.contracts: Dict[str, EscrowContract] = {}
        self.pending: List[Dict[str, Any]] = []
        self.chain: List[Block] = [self._create_genesis_block()]

    def _create_genesis_block(self) -> Block:
        genesis = Block(0, [{"info": "Genesis Block"}], "0", timestamp=0)
        genesis.mine(self.difficulty)
        return genesis

    def deploy(self, contract: EscrowContract) -> None:
        if contract.address in self.contracts:
            raise ContractError("contract address already exists")
        self.contracts[contract.address] = contract
        self.pending.append({
            "sender": contract.buyer,
            "contract": contract.address,
            "function": "deploy",
            "value": 0,
            "status": "SUCCESS",
        })

    def send(self, sender: str, address: str, function: str, value: int = 0) -> Dict[str, Any]:
        if address not in self.contracts:
            raise ContractError(f"unknown contract address: {address}")

        contract = self.contracts[address]
        height = len(self.chain)
        try:
            if function not in self.PUBLIC_FUNCTIONS:
                raise ContractError("unknown function")
            getattr(contract, function)(sender, value, height)
            status = "SUCCESS"
        except ContractError as error:
            status = f"REVERTED: {error}"

        transaction = {
            "sender": sender,
            "contract": address,
            "function": function,
            "value": value,
            "status": status,
        }
        self.pending.append(transaction)
        return transaction

    def mine_pending(self) -> Optional[Block]:
        if not self.pending:
            return None
        block = Block(
            index=len(self.chain),
            transactions=self.pending.copy(),
            previous_hash=self.chain[-1].hash,
        )
        block.mine(self.difficulty)
        self.chain.append(block)
        self.pending.clear()
        return block

    def history(self, address: str) -> List[Tuple[int, Dict[str, Any]]]:
        events = []
        for block in self.chain[1:]:
            for transaction in block.transactions:
                if transaction.get("contract") == address:
                    events.append((block.index, transaction))
        return events

    def is_valid(self) -> Tuple[bool, Optional[int]]:
        for index, current in enumerate(self.chain):
            if current.hash != current.compute_hash():
                return False, index
            if not current.hash.startswith("0" * self.difficulty):
                return False, index
            if index > 0 and current.previous_hash != self.chain[index - 1].hash:
                return False, index
        return True, None


def run_demo(difficulty: int = DEFAULT_DIFFICULTY, simulate_tampering: bool = True) -> None:
    blockchain = SmartContractChain(difficulty=difficulty)
    address = "0xESC1001"
    contract = EscrowContract(
        address=address,
        buyer="Alice",
        seller="Bob",
        amount=50,
        deadline=12,
        balances=blockchain.balances,
    )

    def show_mined_block(block: Optional[Block]) -> None:
        if block is None:
            return
        print(
            f"Block #{block.index} mined | nonce={block.nonce:<6} | "
            f"hash={block.hash[:20]}..."
        )

    print(f"Running escrow smart contract {address}")
    blockchain.deploy(contract)
    show_mined_block(blockchain.mine_pending())

    steps = [
        ("Mallory", "deposit", 50),       # rejected: not the buyer
        ("Alice", "deposit", 50),         # accepted
        ("Alice", "release", 0),          # rejected: delivery not confirmed
        ("Bob", "mark_delivered", 0),     # accepted
        ("Alice", "release", 0),          # accepted
    ]

    for sender, function, value in steps:
        transaction = blockchain.send(sender, address, function, value)
        print(f"{sender} -> {function}: {transaction['status']}")
        show_mined_block(blockchain.mine_pending())

    print("\nContract call history:")
    for block_index, transaction in blockchain.history(address):
        print(
            f" Block {block_index}: {transaction['sender']:<8}"
            f"{transaction['function']:<16}{transaction['status']}"
        )

    print(f"\nFinal state: {contract.state}")
    print(f"Balances: {blockchain.balances}")
    valid, bad_block = blockchain.is_valid()
    print(f"\nChain valid: {valid}")

    if simulate_tampering:
        print("\nSimulating tampering with Block #3...")
        blockchain.chain[3].transactions[0]["value"] = 5
        valid, bad_block = blockchain.is_valid()
        print(f"Chain valid: {valid}")
        if not valid:
            print(f"Tampering detected at Block #{bad_block}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Smart Contract Escrow blockchain demo.")
    parser.add_argument("--difficulty", type=int, default=DEFAULT_DIFFICULTY,
                        help="Proof-of-Work leading-zero difficulty (default: 3)")
    parser.add_argument("--no-tamper", action="store_true",
                        help="Skip the deliberate tampering demonstration")
    args = parser.parse_args()
    run_demo(difficulty=args.difficulty, simulate_tampering=not args.no_tamper)


if __name__ == "__main__":
    main()
