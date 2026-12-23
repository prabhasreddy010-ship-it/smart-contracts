# Smart Contract Escrow System

A Python educational prototype based on the **Smart Contracts** PBL report. It demonstrates a buyer–seller escrow contract and a small proof-of-work blockchain.

## Features

- Escrow states: `CREATED`, `FUNDED`, `DELIVERED`, `COMPLETED`, and `REFUNDED`
- Buyer-only deposit and release; seller-only delivery confirmation
- Rejected calls recorded with a `REVERTED` status
- SHA-256 block hashes and previous-block hash links
- Proof of Work mining (default difficulty: 3 leading zeroes)
- Contract transaction history and blockchain validation
- Optional tampering demonstration

## Requirements

- Python 3.9 or newer
- No third-party packages are required

## Run

```bash
python main.py
```

Skip the tampering demonstration:

```bash
python main.py --no-tamper
```

Use a lower mining difficulty for a faster demonstration:

```bash
python main.py --difficulty 2
```

## Project structure

```text
smart-contracts-escrow/
├── main.py
├── test_smart_contract.py
├── README.md
├── requirements.txt
└── .gitignore
```

## Expected demonstration

The demo deploys an escrow contract for 50 units. An unauthorized deposit and a premature release are rejected. The buyer deposits, the seller confirms delivery, and the buyer releases the payment. The final contract state is `COMPLETED`; the chain validates before the deliberate tampering test and reports the altered block afterward.

## Important note

This is a local educational simulation, not a production blockchain or a real-money escrow service. It runs on one machine, keeps state in memory, and does not implement network consensus, digital signatures, wallet security, or persistent storage.
