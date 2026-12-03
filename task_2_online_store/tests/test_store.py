import pytest
from unittest.mock import MagicMock
from app.store import (
    Product,
    ProductRepository,
    CartService,
    PaymentService,
    OrderService,
)


@pytest.fixture
def repo() -> ProductRepository:
    return ProductRepository()


@pytest.fixture
def populated_repo(repo: ProductRepository) -> ProductRepository:
    repo.add_product(Product(id=1, name="Laptop", price=1000.0, quantity=10))
    repo.add_product(Product(id=2, name="Mouse", price=50.0, quantity=20))
    return repo


def test_add_product(populated_repo: ProductRepository) -> None:
    new_prod = Product(id=3, name="Keyboard", price=150.0, quantity=5)
    populated_repo.add_product(new_prod)
    assert populated_repo.get_product(3).name == "Keyboard"


def test_get_all_products(populated_repo: ProductRepository) -> None:
    assert len(populated_repo.get_all_products()) == 2


def test_remove_product(populated_repo: ProductRepository) -> None:
    populated_repo.remove_product(1)
    assert populated_repo.get_product(1) is None


@pytest.mark.parametrize("price, quantity, expected_error", [
    (-10.0, 1, "ціна не може бути від'ємною"),
    (100.0, -5, "кількість не може бути від'ємною"),
])
def test_invalid_product_data(repo: ProductRepository, price: float, quantity: int, expected_error: str) -> None:
    with pytest.raises(ValueError, match=expected_error):
        repo.add_product(Product(id=4, name="Invalid", price=price, quantity=quantity))


@pytest.fixture
def mock_repo() -> MagicMock:
    """для ізольованого тестування CartService"""
    return MagicMock(spec=ProductRepository)


@pytest.fixture
def cart(mock_repo: MagicMock) -> CartService:
    """кошик, що використовує МОК репозиторію, а не реальний"""
    return CartService(mock_repo)


def test_add_to_cart_unit(cart: CartService, mock_repo: MagicMock) -> None:
    mock_repo.get_product.return_value = Product(1, "Laptop", 1000.0, 10)
    cart.add_to_cart(1, 2)
    assert cart.get_cart_items()[1] == 2
    mock_repo.get_product.assert_called_once_with(1)


def test_change_quantity_unit(cart: CartService, mock_repo: MagicMock) -> None:
    mock_repo.get_product.return_value = Product(1, "Laptop", 1000.0, 10)
    cart.add_to_cart(1, 1)
    cart.change_quantity(1, 5)
    assert cart.get_cart_items()[1] == 5


def test_calculate_total_unit(cart: CartService, mock_repo: MagicMock) -> None:
    mock_repo.get_product.side_effect = lambda pid: {
        1: Product(1, "Laptop", 1000.0, 10),
        2: Product(2, "Mouse", 50.0, 20)
    }.get(pid)
    cart.add_to_cart(1, 1)
    cart.add_to_cart(2, 2)
    assert cart.calculate_total() == 1100.0


@pytest.mark.parametrize("product_id, quantity, expected_error", [
    (99, 1, "товар відсутній у каталозі"),
    (1, 11, "недостатня кількість товару"),
    (1, 0, "кількість має бути більше нуля"),
])
def test_cart_errors_unit(cart: CartService, mock_repo: MagicMock, product_id: int, quantity: int, expected_error: str) -> None:
    if product_id == 99:
        mock_repo.get_product.return_value = None
    else:
        mock_repo.get_product.return_value = Product(1, "Laptop", 1000.0, 10)
    with pytest.raises(ValueError, match=expected_error):
        cart.add_to_cart(product_id, quantity)


def test_remove_from_cart_unit(cart: CartService, mock_repo: MagicMock) -> None:
    mock_repo.get_product.return_value = Product(1, "Laptop", 1000.0, 10)
    cart.add_to_cart(1, 2)
    cart.remove_from_cart(1)
    assert len(cart.get_cart_items()) == 0


def test_clear_cart_unit(cart: CartService, mock_repo: MagicMock) -> None:
    mock_repo.get_product.return_value = Product(1, "Laptop", 1000.0, 10)
    cart.add_to_cart(1, 1)
    cart.clear_cart()
    assert cart.calculate_total() == 0.0


def test_change_quantity_to_zero_removes_item_unit(cart: CartService, mock_repo: MagicMock) -> None:
    mock_repo.get_product.return_value = Product(1, "Laptop", 1000.0, 10)
    cart.add_to_cart(1, 1)
    cart.change_quantity(1, 0)
    assert len(cart.get_cart_items()) == 0


def test_calculate_empty_cart_total_unit(cart: CartService) -> None:
    assert cart.calculate_total() == 0.0


@pytest.mark.parametrize("amount, expected", [
    (100, "SUCCESS"),
    (9999, "SUCCESS"),
    (15000, "FAILED"),
])
def test_real_payment_service(amount: float, expected: str) -> None:
    real_payment = PaymentService()
    assert real_payment.process_payment(amount) == expected


def test_payment_invalid_amount() -> None:
    real_payment = PaymentService()
    with pytest.raises(ValueError, match="неправильна сума оплати"):
        real_payment.process_payment(-50)


@pytest.fixture
def mock_cart() -> MagicMock:
    return MagicMock(spec=CartService)


@pytest.fixture
def mock_payment() -> MagicMock:
    return MagicMock(spec=PaymentService)


@pytest.fixture
def order_service_unit(mock_repo: MagicMock, mock_cart: MagicMock, mock_payment: MagicMock) -> OrderService:
    return OrderService(mock_repo, mock_cart, mock_payment)


def test_create_order_unit_success(order_service_unit: OrderService, mock_cart: MagicMock, mock_payment: MagicMock, mock_repo: MagicMock) -> None:
    mock_cart.get_cart_items.return_value = {1: 2}
    mock_cart.calculate_total.return_value = 2000.0
    mock_repo.get_product.return_value = Product(1, "Laptop", 1000.0, 10)
    mock_payment.process_payment.return_value = "SUCCESS"

    order = order_service_unit.create_order(101)

    assert order["id"] == 101
    assert order["status"] == "Paid"
    mock_payment.process_payment.assert_called_once_with(2000.0)
    mock_repo.reduce_stock.assert_called_once_with(1, 2)
    mock_cart.clear_cart.assert_called_once()


def test_order_empty_cart_unit(order_service_unit: OrderService, mock_cart: MagicMock) -> None:
    mock_cart.get_cart_items.return_value = {}
    with pytest.raises(ValueError, match="пустий кошик"):
        order_service_unit.create_order(102)


def test_order_payment_error_unit(order_service_unit: OrderService, mock_cart: MagicMock, mock_payment: MagicMock, mock_repo: MagicMock) -> None:
    mock_cart.get_cart_items.return_value = {1: 1}
    mock_cart.calculate_total.return_value = 1000.0
    mock_repo.get_product.return_value = Product(1, "Laptop", 1000.0, 10)
    mock_payment.process_payment.side_effect = Exception("Bank is down")
    with pytest.raises(RuntimeError, match="помилка платіжного сервісу"):
        order_service_unit.create_order(104)


def test_get_order_status_not_found_unit(order_service_unit: OrderService) -> None:
    with pytest.raises(ValueError, match="замовлення не знайдено"):
        order_service_unit.get_order_status(999)


def test_duplicate_order_unit(order_service_unit: OrderService, mock_cart: MagicMock, mock_payment: MagicMock, mock_repo: MagicMock) -> None:
    mock_cart.get_cart_items.return_value = {1: 1}
    mock_cart.calculate_total.return_value = 1000.0
    mock_repo.get_product.return_value = Product(1, "Laptop", 1000.0, 10)
    mock_payment.process_payment.return_value = "SUCCESS"

    order_service_unit.create_order(103)

    with pytest.raises(ValueError, match="замовлення з ID 103 вже існує"):
        order_service_unit.create_order(103)


def test_full_integration_scenario(populated_repo: ProductRepository) -> None:
    """Тест 1-8 з завдання: Перевірка реальної взаємодії всіх сервісів."""
    cart = CartService(populated_repo)
    mock_payment = MagicMock(spec=PaymentService)
    order_service = OrderService(populated_repo, cart, mock_payment)

    cart.add_to_cart(1, 1)
    cart.add_to_cart(2, 1)
    assert cart.calculate_total() == 1050.0

    mock_payment.process_payment.return_value = "SUCCESS"
    order_service.create_order(order_id=101)

    mock_payment.process_payment.assert_called_once_with(1050.0)
    assert order_service.get_order_status(101) == "Paid"
    assert populated_repo.get_product(1).quantity == 9
    assert populated_repo.get_product(2).quantity == 19
    assert cart.get_cart_items() == {}


def test_integration_payment_failure_no_stock_change(populated_repo: ProductRepository) -> None:
    """тест для перевірки, що при збої оплати склад не змінюється"""
    cart = CartService(populated_repo)
    mock_payment = MagicMock(spec=PaymentService)
    order_service = OrderService(populated_repo, cart, mock_payment)

    cart.add_to_cart(1, 1)
    mock_payment.process_payment.return_value = "FAILED"

    with pytest.raises(RuntimeError, match="оплата не пройшла. статус FAILED"):
        order_service.create_order(105)

    assert populated_repo.get_product(1).quantity == 10