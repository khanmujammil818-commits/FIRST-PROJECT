"""Educational Bank Account Management System. Run with: python bank_account.py"""

import sqlite3
from contextlib import closing

class Database:
    def __init__(self, path="bank.db"):
        self.path = path
        self.initialize()

    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self):
        with closing(self.connect()) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    account_no TEXT PRIMARY KEY,
                    holder_name TEXT NOT NULL,
                    balance REAL NOT NULL DEFAULT 0 CHECK(balance >= 0)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_no TEXT NOT NULL,
                    transaction_type TEXT NOT NULL,
                    amount REAL NOT NULL,
                    note TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(account_no) REFERENCES accounts(account_no)
                )
            """)
            conn.commit()

    def account_exists(self, account_no):
        with closing(self.connect()) as conn:
            return conn.execute(
                "SELECT 1 FROM accounts WHERE account_no = ?", (account_no,)
            ).fetchone() is not None

    def create_account(self, account_no, holder_name):
        with closing(self.connect()) as conn:
            conn.execute(
                "INSERT INTO accounts(account_no, holder_name) VALUES (?, ?)",
                (account_no, holder_name)
            )
            conn.commit()

    def get_account(self, account_no):
        with closing(self.connect()) as conn:
            row = conn.execute(
                "SELECT account_no, holder_name, balance FROM accounts WHERE account_no = ?",
                (account_no,)
            ).fetchone()
            return dict(row) if row else None

    def change_balance(self, account_no, delta, transaction_type, note):
        with closing(self.connect()) as conn:
            try:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT balance FROM accounts WHERE account_no = ?", (account_no,)
                ).fetchone()
                if row is None:
                    raise KeyError("Account not found.")
                new_balance = round(row["balance"] + delta, 2)
                if new_balance < 0:
                    raise ValueError("Insufficient funds.")
                conn.execute(
                    "UPDATE accounts SET balance = ? WHERE account_no = ?",
                    (new_balance, account_no)
                )
                conn.execute(
                    """INSERT INTO transactions(account_no, transaction_type, amount, note)
                       VALUES (?, ?, ?, ?)""",
                    (account_no, transaction_type, abs(delta), note)
                )
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def get_transactions(self, account_no):
        with closing(self.connect()) as conn:
            rows = conn.execute(
                """SELECT transaction_type, amount, note, created_at
                   FROM transactions WHERE account_no = ? ORDER BY id DESC""",
                (account_no,)
            ).fetchall()
            return [dict(row) for row in rows]


import secrets

class Bank:
    def __init__(self, database_path="bank.db"):
        self.db = Database(database_path)

    @staticmethod
    def _validate_amount(amount):
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        if round(amount, 2) != amount:
            raise ValueError("Use no more than two decimal places.")

    def create_account(self, holder_name):
        holder_name = holder_name.strip()
        if not holder_name:
            raise ValueError("Account holder name cannot be empty.")
        account_no = str(secrets.randbelow(90000000) + 10000000)
        while self.db.account_exists(account_no):
            account_no = str(secrets.randbelow(90000000) + 10000000)
        self.db.create_account(account_no, holder_name)
        return account_no

    def get_balance(self, account_no):
        account = self.db.get_account(account_no)
        if account is None:
            raise KeyError("Account not found.")
        return account["balance"]

    def deposit(self, account_no, amount):
        self._validate_amount(amount)
        if not self.db.account_exists(account_no):
            raise KeyError("Account not found.")
        self.db.change_balance(account_no, amount, "DEPOSIT", "Cash deposit")

    def withdraw(self, account_no, amount):
        self._validate_amount(amount)
        balance = self.get_balance(account_no)
        if amount > balance:
            raise ValueError("Insufficient funds.")
        self.db.change_balance(account_no, -amount, "WITHDRAWAL", "Cash withdrawal")

    def get_history(self, account_no):
        if not self.db.account_exists(account_no):
            raise KeyError("Account not found.")
        return self.db.get_transactions(account_no)



def main():
    bank = Bank()
    print("\n=== BANK ACCOUNT MANAGEMENT ===")

    while True:
        print("\n1. Create account")
        print("2. Check balance")
        print("3. Deposit")
        print("4. Withdraw")
        print("5. Transaction history")
        print("6. Exit")
        choice = input("Choose an option: ").strip()

        try:
            if choice == "1":
                name = input("Account holder name: ").strip()
                account_no = bank.create_account(name)
                print(f"Account created. Your account number is {account_no}")
            elif choice == "2":
                account_no = input("Account number: ").strip()
                print(f"Balance: €{bank.get_balance(account_no):.2f}")
            elif choice == "3":
                account_no = input("Account number: ").strip()
                amount = float(input("Deposit amount (€): "))
                bank.deposit(account_no, amount)
                print("Deposit successful.")
            elif choice == "4":
                account_no = input("Account number: ").strip()
                amount = float(input("Withdrawal amount (€): "))
                bank.withdraw(account_no, amount)
                print("Withdrawal successful.")
            elif choice == "5":
                account_no = input("Account number: ").strip()
                history = bank.get_history(account_no)
                if not history:
                    print("No transactions found.")
                for item in history:
                    print(f"{item['created_at']} | {item['transaction_type']} | "
                          f"€{item['amount']:.2f} | {item['note']}")
            elif choice == "6":
                print("Thank you for using the bank system.")
                break
            else:
                print("Invalid option. Please choose 1–6.")
        except (ValueError, KeyError) as error:
            print(f"Error: {error}")

if __name__ == "__main__":
    main()
