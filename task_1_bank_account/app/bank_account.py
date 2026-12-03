class BankAccount:
    def __init__(self, owner, initial_balance=0):
        if not owner:
            raise ValueError("власник рахунку обов'язковий")
        if initial_balance < 0:
            raise ValueError("початковий баланс не може бути від'ємним")

        self.owner = owner
        self.balance = initial_balance
        self.transaction_history = []

        if initial_balance > 0:
            self.transaction_history.append(f"початковий баланс = {initial_balance}")

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("сума для внесення повинна бути більше нуля")

        self.balance += amount
        self.transaction_history.append(f"внесено {amount}")

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("сума для зняття повинна бути більше нуля")
        if amount > self.balance:
            raise ValueError("недостатньо коштів")

        self.balance -= amount
        self.transaction_history.append(f"знято {amount}")

    def transfer(self, another_account, amount):
        if not isinstance(another_account, BankAccount):
            raise TypeError("отримувач має бути користувачем BankAccount")
        if another_account is self:
            raise ValueError("неможливо перевести кошти на той самий рахунок")
        if amount <= 0:
            raise ValueError("сума переведення повинна бути більше нуля")
        if amount > self.balance:
            raise ValueError("недостатньо коштів")

        self.balance -= amount
        another_account.balance += amount

        self.transaction_history.append(f"переведення для {another_account.owner} -{amount}")
        another_account.transaction_history.append(f"переведення від {self.owner} +{amount}")

    def get_balance(self):
        return self.balance

    def get_transaction_history(self):
        return self.transaction_history