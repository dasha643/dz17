import pytest
from app.bank_account import BankAccount


@pytest.fixture
def empty_account():
    return BankAccount("Іван", 0)


@pytest.fixture
def rich_account():
    return BankAccount("Марія", 1000)


@pytest.fixture
def another_account():
    return BankAccount("Петро", 500)


@pytest.fixture
def negative_account_creator():
    def _create(owner, balance):
        return BankAccount(owner, balance)

    return _create


def test_init_without_owner():
    """тест 1. помилка при створенні без власника"""
    with pytest.raises(ValueError, match="власник рахунку обов'язковий"):
        BankAccount("")


def test_init_negative_balance(negative_account_creator):
    """тест 2. помилка при від'ємному початковому балансі"""
    with pytest.raises(ValueError, match="початковий баланс не може бути від'ємним"):
        negative_account_creator("Іван", -1)


def test_init_valid_data(rich_account):
    """тест 3. успішне створення з даними"""
    assert rich_account.owner == "Марія"
    assert rich_account.get_balance() == 1000
    history = rich_account.get_transaction_history()
    assert len(history) == 1
    assert "початковий баланс = 1000" in history[0]


@pytest.mark.parametrize("invalid_amount", [0, -1, -100])
def test_deposit_invalid_amounts(empty_account, invalid_amount):
    """тест 4, 5, 6. спроба внести нульову або від'ємну суму"""
    with pytest.raises(ValueError, match="сума для внесення повинна бути більше нуля"):
        empty_account.deposit(invalid_amount)


def test_deposit_valid(empty_account):
    """тест 7. успішне поповнення"""
    empty_account.deposit(500)
    assert empty_account.get_balance() == 500
    assert empty_account.get_transaction_history()[-1] == "внесено 500"


@pytest.mark.parametrize("invalid_amount", [0, -50])
def test_withdraw_invalid_amounts(rich_account, invalid_amount):
    """тест 8, 9. спроба зняти нульову або від'ємну суму"""
    with pytest.raises(ValueError, match="сума для зняття повинна бути більше нуля"):
        rich_account.withdraw(invalid_amount)


def test_withdraw_more_than_balance(rich_account):
    """тест 10. спроба зняти більше, ніж є на рахунку"""
    with pytest.raises(ValueError, match="недостатньо коштів"):
        rich_account.withdraw(1001)


def test_withdraw_exact_balance(rich_account):
    """тест 11. спроба зняти весь баланс"""
    rich_account.withdraw(1000)
    assert rich_account.get_balance() == 0
    assert rich_account.get_transaction_history()[-1] == "знято 1000"


def test_withdraw_valid(rich_account):
    """тест 12. успішне зняття коштів"""
    rich_account.withdraw(300)
    assert rich_account.get_balance() == 700


def test_transfer_to_self(rich_account):
    """тест 13. спроба перевести кошти на той самий рахунок"""
    with pytest.raises(ValueError, match="неможливо перевести кошти на той самий рахунок"):
        rich_account.transfer(rich_account, 100)


@pytest.mark.parametrize("invalid_amount", [0, -200])
def test_transfer_invalid_amounts(rich_account, another_account, invalid_amount):
    """тест 14, 15. спроба перевести нульову або від'ємну суму"""
    with pytest.raises(ValueError, match="сума переведення повинна бути більше нуля"):
        rich_account.transfer(another_account, invalid_amount)


def test_transfer_insufficient_funds(rich_account, another_account):
    """тест 16. спроба перевести більше, ніж є на рахунку"""
    with pytest.raises(ValueError, match="недостатньо коштів"):
        rich_account.transfer(another_account, 1500)


def test_transfer_success_balances(rich_account, another_account):
    """тест 17. перевірка балансів після переведення"""
    rich_account.transfer(another_account, 400)
    assert rich_account.get_balance() == 600
    assert another_account.get_balance() == 900


def test_transfer_success_history(rich_account, another_account):
    """тест 18. перевірка історії транзакцій обох рахунків після переведення"""
    rich_account.transfer(another_account, 250)
    sender_history = rich_account.get_transaction_history()
    assert len(sender_history) == 2
    assert "переведення для Петро -250" in sender_history[-1]

    receiver_history = another_account.get_transaction_history()
    assert len(receiver_history) == 2
    assert "переведення від Марія +250" in receiver_history[-1]


def test_failed_withdraw_keeps_history_unchanged(rich_account):
    """тест 19. невдале зняття не повинно додаватися в запис історії"""
    history_length_before = len(rich_account.get_transaction_history())
    balance_before = rich_account.get_balance()

    try:
        rich_account.withdraw(5000)
    except ValueError:
        pass

    assert rich_account.get_balance() == balance_before
    assert len(rich_account.get_transaction_history()) == history_length_before


def test_failed_deposit_keeps_history_unchanged(empty_account):
    """тест 20. невдале поповнення не повинно додаватися в запис історії"""
    history_length_before = len(empty_account.get_transaction_history())

    try:
        empty_account.deposit(-10)
    except ValueError:
        pass

    assert empty_account.get_balance() == 0
    assert len(empty_account.get_transaction_history()) == history_length_before


def test_failed_transfer_keeps_history_unchanged(rich_account, another_account):
    """тест 21. невдале переведення не повинне змінювати історію обох рахунків"""
    sender_history_len = len(rich_account.get_transaction_history())
    receiver_history_len = len(another_account.get_transaction_history())

    try:
        rich_account.transfer(another_account, 9999)
    except ValueError:
        pass

    assert len(rich_account.get_transaction_history()) == sender_history_len
    assert len(another_account.get_transaction_history()) == receiver_history_len


def test_get_transaction_history_returns_list(empty_account):
    """тест 22. перевірка, що метод історії повертає список"""
    assert isinstance(empty_account.get_transaction_history(), list)