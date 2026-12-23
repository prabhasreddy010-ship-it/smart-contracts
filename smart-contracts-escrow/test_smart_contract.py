import unittest

from main import ContractError, EscrowContract, SmartContractChain


class SmartContractTests(unittest.TestCase):
    def setUp(self):
        self.chain = SmartContractChain(difficulty=1)
        self.contract = EscrowContract(
            "0xTEST", "Alice", "Bob", 50, 12, self.chain.balances
        )
        self.chain.deploy(self.contract)
        self.chain.mine_pending()

    def test_unauthorized_deposit_is_reverted(self):
        tx = self.chain.send("Mallory", "0xTEST", "deposit", 50)
        self.assertTrue(tx["status"].startswith("REVERTED"))
        self.assertEqual(self.contract.state, "CREATED")
        self.assertEqual(self.chain.balances["Alice"], 100)

    def test_happy_path_completes_escrow(self):
        self.chain.send("Alice", "0xTEST", "deposit", 50)
        self.chain.mine_pending()
        self.chain.send("Bob", "0xTEST", "mark_delivered")
        self.chain.mine_pending()
        self.chain.send("Alice", "0xTEST", "release")
        self.chain.mine_pending()

        self.assertEqual(self.contract.state, "COMPLETED")
        self.assertEqual(self.chain.balances["Alice"], 50)
        self.assertEqual(self.chain.balances["Bob"], 70)
        self.assertEqual(self.contract.holding, 0)
        self.assertEqual(self.chain.is_valid(), (True, None))

    def test_tampering_is_detected(self):
        self.chain.send("Alice", "0xTEST", "deposit", 50)
        self.chain.mine_pending()
        self.chain.chain[1].transactions[0]["value"] = 999
        valid, bad_block = self.chain.is_valid()
        self.assertFalse(valid)
        self.assertEqual(bad_block, 1)

    def test_unknown_contract_raises_error(self):
        with self.assertRaises(ContractError):
            self.chain.send("Alice", "missing", "deposit", 50)


if __name__ == "__main__":
    unittest.main()
