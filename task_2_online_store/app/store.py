class Product:
    """модель товару в інтернет-магазині"""
    def __init__(self, id: int, name: str, price: float, quantity: int):
        self.id = id
        self.name = name
        self.price = price
        self.quantity = quantity

    def __repr__(self) -> str:
        return f"Product(id={self.id}, name='{self.name}', price={self.price}, quantity={self.quantity})"


class ProductRepository:
    """репозиторій для управління каталогом товарів"""
    def __init__(self):
        self._products: dict[int, Product] = {}

    def add_product(self, product: Product) -> None:
        """додає новий товар до каталогу"""
        if product.price < 0:
            raise ValueError("ціна не може бути від'ємною")
        if product.quantity < 0:
            raise ValueError("кількість не може бути від'ємною")
        self._products[product.id] = product

    def get_product(self, product_id: int) -> Product | None:
        """отримує товар за його ідентифікатором"""
        return self._products.get(product_id)

    def get_all_products(self) -> list[Product]:
        """отримує список усіх товарів у каталозі"""
        return list(self._products.values())

    def remove_product(self, product_id: int) -> None:
        """видаляє товар з каталогу за його ID"""
        if product_id in self._products:
            del self._products[product_id]

    def reduce_stock(self, product_id: int, quantity: int) -> None:
        """зменшує кількість товару на складі"""
        product = self.get_product(product_id)
        if not product:
            raise ValueError("товар відсутній у каталозі")
        if product.quantity < quantity:
            raise ValueError("недостатня кількість товару")
        product.quantity -= quantity


class CartService:
    """сервіс для управління кошиком"""
    def __init__(self, repository: ProductRepository):
        self.repository = repository
        self._cart: dict[int, int] = {}  # {product_id: quantity}

    def add_to_cart(self, product_id: int, quantity: int) -> None:
        """додає товар до кошика"""
        if quantity <= 0:
            raise ValueError("кількість має бути більше нуля")
        product = self.repository.get_product(product_id)
        if not product:
            raise ValueError("товар відсутній у каталозі")
        if product.quantity < quantity:
            raise ValueError("недостатня кількість товару")

        self._cart[product_id] = self._cart.get(product_id, 0) + quantity

    def remove_from_cart(self, product_id: int) -> None:
        """видаляє товар з кошика"""
        if product_id in self._cart:
            del self._cart[product_id]

    def change_quantity(self, product_id: int, quantity: int) -> None:
        """змінює кількість конкретного товару в кошику"""
        if product_id not in self._cart:
            raise ValueError("товару немає в кошику")
        if quantity <= 0:
            self.remove_from_cart(product_id)
            return

        product = self.repository.get_product(product_id)
        if product and product.quantity < quantity:
            raise ValueError("недостатня кількість товару")
        self._cart[product_id] = quantity

    def calculate_total(self) -> float:
        """розраховує загальну вартість товарів у кошику"""
        total = 0.0
        for product_id, qty in self._cart.items():
            product = self.repository.get_product(product_id)
            if product:
                total += product.price * qty
        return total

    def get_cart_items(self) -> dict[int, int]:
        """повертає копію вмісту кошика"""
        return self._cart.copy()

    def clear_cart(self) -> None:
        """очищає кошик повністю"""
        self._cart.clear()


class PaymentService:
    """сервіс для імітації платіжних операцій"""
    def process_payment(self, amount: float) -> str:
        """імітує процес оплати"""
        if amount <= 0:
            raise ValueError("неправильна сума оплати")
        if amount > 10000:
            return "FAILED"
        return "SUCCESS"


class OrderService:
    """сервіс для оформлення замовлень"""
    def __init__(self, repository: ProductRepository, cart: CartService, payment: PaymentService):
        self.repository = repository
        self.cart = cart
        self.payment = payment
        self._orders: dict[int, dict] = {}

    def create_order(self, order_id: int) -> dict:
        """створює нове замовлення на основі вмісту кошика"""
        if order_id in self._orders:
            raise ValueError(f"замовлення з ID {order_id} вже існує")

        cart_items = self.cart.get_cart_items()
        if not cart_items:
            raise ValueError("пустий кошик")

        total_amount = self.cart.calculate_total()

        for product_id, qty in cart_items.items():
            product = self.repository.get_product(product_id)
            if not product or product.quantity < qty:
                raise ValueError(f"недостатньо товару {product_id}")

        try:
            payment_status = self.payment.process_payment(total_amount)
        except Exception as exp:
            raise RuntimeError(f"помилка платіжного сервісу {str(exp)}")

        if payment_status != "SUCCESS":
            raise RuntimeError(f"оплата не пройшла. статус {payment_status}")

        for product_id, qty in cart_items.items():
            self.repository.reduce_stock(product_id, qty)

        order = {
            "id": order_id,
            "items": cart_items,
            "total": total_amount,
            "status": "Paid"
        }
        self._orders[order_id] = order
        self.cart.clear_cart()
        return order

    def get_order_status(self, order_id: int) -> str:
        """повертає статус замовлення"""
        if order_id not in self._orders:
            raise ValueError("замовлення не знайдено")
        return self._orders[order_id]["status"]