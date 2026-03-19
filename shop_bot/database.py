"""
База данных SQLite для интернет-магазина.
Production-ready с валидацией, индексами и защитой от SQL-инъекций.
"""
import sqlite3
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from contextlib import contextmanager

from shop_bot.config import config

logger = logging.getLogger(__name__)

# Валидация
MAX_NAME_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 1000
MAX_PHONE_LENGTH = 20
MAX_ADDRESS_LENGTH = 500
MAX_COMMENT_LENGTH = 500
VALID_STATUSES = {"pending", "paid", "shipped", "completed", "cancelled"}


def sanitize_string(value: str, max_length: int) -> str:
    """Очистка и обрезка строки."""
    if not value:
        return ""
    return str(value).strip()[:max_length]


def validate_price(price: float) -> float:
    """Валидация цены."""
    if price < 0:
        raise ValueError("Цена не может быть отрицательной")
    return round(price, 2)


def validate_quantity(qty: int) -> int:
    """Валидация количества."""
    if qty < 0:
        raise ValueError("Количество не может быть отрицательным")
    return qty


@dataclass
class Category:
    id: int
    name: str
    description: str = ""


@dataclass
class Product:
    id: int
    category_id: int
    name: str
    description: str
    price: float
    image_url: Optional[str] = None
    stock: int = 0
    is_active: bool = True


@dataclass
class CartItem:
    id: int
    user_id: int
    product_id: int
    quantity: int
    product: Optional[Product] = None


@dataclass
class Order:
    id: int
    user_id: int
    total: float
    status: str
    created_at: datetime
    phone: str = ""
    address: str = ""
    comment: str = ""


@dataclass
class OrderItem:
    id: int
    order_id: int
    product_id: int
    quantity: int
    price: float


class Database:
    """SQLite база данных с защитой и оптимизацией."""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or config.db_path
        self._init_db()
    
    @contextmanager
    def _get_connection(self):
        """Контекстный менеджер для соединения."""
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def _init_db(self):
        """Инициализация схемы БД."""
        with self._get_connection() as conn:
            cur = conn.cursor()
            
            cur.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL CHECK(length(name) <= 100),
                    description TEXT DEFAULT '' CHECK(length(description) <= 1000),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cur.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL,
                    name TEXT NOT NULL CHECK(length(name) <= 100),
                    description TEXT DEFAULT '' CHECK(length(description) <= 1000),
                    price REAL NOT NULL CHECK(price >= 0),
                    image_url TEXT,
                    stock INTEGER DEFAULT 0 CHECK(stock >= 0),
                    is_active INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
                )
            """)
            
            cur.execute("""
                CREATE TABLE IF NOT EXISTS cart (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    quantity INTEGER DEFAULT 1 CHECK(quantity > 0),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
                    UNIQUE(user_id, product_id)
                )
            """)
            
            cur.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    total REAL NOT NULL CHECK(total >= 0),
                    status TEXT DEFAULT 'pending' CHECK(status IN ('pending','paid','shipped','completed','cancelled')),
                    phone TEXT DEFAULT '' CHECK(length(phone) <= 20),
                    address TEXT DEFAULT '' CHECK(length(address) <= 500),
                    comment TEXT DEFAULT '' CHECK(length(comment) <= 500),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cur.execute("""
                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL CHECK(quantity > 0),
                    price REAL NOT NULL CHECK(price >= 0),
                    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
                )
            """)
            
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    username TEXT,
                    full_name TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Индексы для производительности
            cur.execute("CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_products_active ON products(is_active)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_cart_user ON cart(user_id)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id)")
    
    # ═══════════════════════════════════════════════════════════
    # CATEGORIES
    # ═══════════════════════════════════════════════════════════
    
    def get_categories(self) -> list[Category]:
        """Все категории."""
        with self._get_connection() as conn:
            rows = conn.execute("SELECT id, name, description FROM categories ORDER BY name").fetchall()
            return [Category(**dict(r)) for r in rows]
    
    def get_category(self, category_id: int) -> Optional[Category]:
        """Категория по ID."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT id, name, description FROM categories WHERE id = ?", (int(category_id),)).fetchone()
            return Category(**dict(row)) if row else None
    
    def add_category(self, name: str, description: str = "") -> int:
        """Добавить категорию."""
        name = sanitize_string(name, MAX_NAME_LENGTH)
        description = sanitize_string(description, MAX_DESCRIPTION_LENGTH)
        
        if not name:
            raise ValueError("Название категории обязательно")
        
        with self._get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO categories (name, description) VALUES (?, ?)",
                (name, description)
            )
            return cur.lastrowid
    
    def update_category(self, category_id: int, name: str, description: str = ""):
        """Обновить категорию."""
        name = sanitize_string(name, MAX_NAME_LENGTH)
        description = sanitize_string(description, MAX_DESCRIPTION_LENGTH)
        
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE categories SET name = ?, description = ? WHERE id = ?",
                (name, description, int(category_id))
            )
    
    def delete_category(self, category_id: int):
        """Удалить категорию (если нет товаров)."""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM categories WHERE id = ?", (int(category_id),))
    
    # ═══════════════════════════════════════════════════════════
    # PRODUCTS
    # ═══════════════════════════════════════════════════════════
    
    def get_products(self, category_id: int = None, active_only: bool = True) -> list[Product]:
        """Товары с фильтрацией."""
        with self._get_connection() as conn:
            query = "SELECT * FROM products WHERE 1=1"
            params = []
            
            if category_id:
                query += " AND category_id = ?"
                params.append(int(category_id))
            
            if active_only:
                query += " AND is_active = 1 AND stock > 0"
            
            query += " ORDER BY name"
            rows = conn.execute(query, params).fetchall()
            return [Product(**dict(r)) for r in rows]
    
    def get_product(self, product_id: int) -> Optional[Product]:
        """Товар по ID."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM products WHERE id = ?", (int(product_id),)).fetchone()
            return Product(**dict(row)) if row else None
    
    def add_product(
        self,
        category_id: int,
        name: str,
        description: str,
        price: float,
        stock: int = 0,
        image_url: str = None
    ) -> int:
        """Добавить товар."""
        name = sanitize_string(name, MAX_NAME_LENGTH)
        description = sanitize_string(description, MAX_DESCRIPTION_LENGTH)
        price = validate_price(price)
        stock = validate_quantity(stock)
        
        if not name:
            raise ValueError("Название товара обязательно")
        
        with self._get_connection() as conn:
            cur = conn.execute(
                """INSERT INTO products (category_id, name, description, price, stock, image_url) 
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (int(category_id), name, description, price, stock, image_url)
            )
            return cur.lastrowid
    
    def update_product(
        self,
        product_id: int,
        name: str = None,
        description: str = None,
        price: float = None,
        stock: int = None,
        image_url: str = None,
        is_active: bool = None
    ):
        """Обновить товар."""
        product = self.get_product(product_id)
        if not product:
            return
        
        with self._get_connection() as conn:
            conn.execute(
                """UPDATE products SET 
                   name = ?, description = ?, price = ?, stock = ?, image_url = ?, is_active = ?
                   WHERE id = ?""",
                (
                    sanitize_string(name, MAX_NAME_LENGTH) if name else product.name,
                    sanitize_string(description, MAX_DESCRIPTION_LENGTH) if description else product.description,
                    validate_price(price) if price is not None else product.price,
                    validate_quantity(stock) if stock is not None else product.stock,
                    image_url if image_url is not None else product.image_url,
                    1 if is_active else 0 if is_active is not None else product.is_active,
                    int(product_id)
                )
            )
    
    def delete_product(self, product_id: int):
        """Удалить товар."""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM cart WHERE product_id = ?", (int(product_id),))
            conn.execute("DELETE FROM products WHERE id = ?", (int(product_id),))
    
    # ═══════════════════════════════════════════════════════════
    # CART
    # ═══════════════════════════════════════════════════════════
    
    def get_cart(self, user_id: int) -> list[CartItem]:
        """Корзина пользователя."""
        with self._get_connection() as conn:
            rows = conn.execute(
                """SELECT c.id, c.user_id, c.product_id, c.quantity,
                          p.id as p_id, p.category_id, p.name, p.description, 
                          p.price, p.stock, p.image_url, p.is_active
                   FROM cart c
                   JOIN products p ON c.product_id = p.id
                   WHERE c.user_id = ? AND p.is_active = 1""",
                (int(user_id),)
            ).fetchall()
            
            items = []
            for r in rows:
                d = dict(r)
                product = Product(
                    id=d['p_id'], category_id=d['category_id'], name=d['name'],
                    description=d['description'], price=d['price'], stock=d['stock'],
                    image_url=d['image_url'], is_active=d['is_active']
                )
                items.append(CartItem(
                    id=d['id'], user_id=d['user_id'], product_id=d['product_id'],
                    quantity=d['quantity'], product=product
                ))
            return items
    
    def add_to_cart(self, user_id: int, product_id: int, quantity: int = 1):
        """Добавить в корзину."""
        quantity = max(1, validate_quantity(quantity))
        
        with self._get_connection() as conn:
            conn.execute(
                """INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)
                   ON CONFLICT(user_id, product_id) DO UPDATE SET quantity = quantity + ?""",
                (int(user_id), int(product_id), quantity, quantity)
            )
    
    def update_cart_quantity(self, user_id: int, product_id: int, quantity: int):
        """Обновить количество в корзине."""
        with self._get_connection() as conn:
            if quantity <= 0:
                conn.execute(
                    "DELETE FROM cart WHERE user_id = ? AND product_id = ?",
                    (int(user_id), int(product_id))
                )
            else:
                conn.execute(
                    "UPDATE cart SET quantity = ? WHERE user_id = ? AND product_id = ?",
                    (validate_quantity(quantity), int(user_id), int(product_id))
                )
    
    def remove_from_cart(self, user_id: int, product_id: int):
        """Удалить из корзины."""
        with self._get_connection() as conn:
            conn.execute(
                "DELETE FROM cart WHERE user_id = ? AND product_id = ?",
                (int(user_id), int(product_id))
            )
    
    def clear_cart(self, user_id: int):
        """Очистить корзину."""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM cart WHERE user_id = ?", (int(user_id),))
    
    def get_cart_total(self, user_id: int) -> float:
        """Сумма корзины."""
        cart = self.get_cart(user_id)
        return sum(item.product.price * item.quantity for item in cart if item.product)
    
    # ═══════════════════════════════════════════════════════════
    # ORDERS
    # ═══════════════════════════════════════════════════════════
    
    def create_order(self, user_id: int, phone: str = "", address: str = "", comment: str = "") -> Optional[int]:
        """Создать заказ из корзины."""
        cart = self.get_cart(user_id)
        if not cart:
            return None
        
        phone = sanitize_string(phone, MAX_PHONE_LENGTH)
        address = sanitize_string(address, MAX_ADDRESS_LENGTH)
        comment = sanitize_string(comment, MAX_COMMENT_LENGTH)
        
        total = sum(item.product.price * item.quantity for item in cart if item.product)
        
        with self._get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO orders (user_id, total, phone, address, comment) VALUES (?, ?, ?, ?, ?)",
                (int(user_id), total, phone, address, comment)
            )
            order_id = cur.lastrowid
            
            for item in cart:
                if item.product:
                    # Проверяем остаток
                    if item.quantity > item.product.stock:
                        raise ValueError(f"Недостаточно товара: {item.product.name}")
                    
                    conn.execute(
                        "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                        (order_id, item.product_id, item.quantity, item.product.price)
                    )
                    conn.execute(
                        "UPDATE products SET stock = stock - ? WHERE id = ?",
                        (item.quantity, item.product_id)
                    )
            
            conn.execute("DELETE FROM cart WHERE user_id = ?", (int(user_id),))
            return order_id
    
    def get_order(self, order_id: int) -> Optional[Order]:
        """Заказ по ID."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM orders WHERE id = ?", (int(order_id),)).fetchone()
            if not row:
                return None
            d = dict(row)
            d['created_at'] = datetime.fromisoformat(d['created_at']) if isinstance(d['created_at'], str) else d['created_at']
            return Order(**d)
    
    def get_order_items(self, order_id: int) -> list[tuple[OrderItem, Product]]:
        """Позиции заказа."""
        with self._get_connection() as conn:
            rows = conn.execute(
                """SELECT oi.*, p.name, p.description, p.category_id, p.image_url, p.stock, p.is_active
                   FROM order_items oi
                   JOIN products p ON oi.product_id = p.id
                   WHERE oi.order_id = ?""",
                (int(order_id),)
            ).fetchall()
            
            items = []
            for r in rows:
                d = dict(r)
                order_item = OrderItem(
                    id=d['id'], order_id=d['order_id'], product_id=d['product_id'],
                    quantity=d['quantity'], price=d['price']
                )
                product = Product(
                    id=d['product_id'], category_id=d['category_id'], name=d['name'],
                    description=d['description'], price=d['price'], image_url=d['image_url'],
                    stock=d['stock'], is_active=d['is_active']
                )
                items.append((order_item, product))
            return items
    
    def get_user_orders(self, user_id: int) -> list[Order]:
        """Заказы пользователя."""
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT 50",
                (int(user_id),)
            ).fetchall()
            
            orders = []
            for r in rows:
                d = dict(r)
                d['created_at'] = datetime.fromisoformat(d['created_at']) if isinstance(d['created_at'], str) else d['created_at']
                orders.append(Order(**d))
            return orders
    
    def get_all_orders(self, status: str = None) -> list[Order]:
        """Все заказы (админ)."""
        with self._get_connection() as conn:
            if status and status in VALID_STATUSES:
                rows = conn.execute(
                    "SELECT * FROM orders WHERE status = ? ORDER BY created_at DESC LIMIT 100",
                    (status,)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM orders ORDER BY created_at DESC LIMIT 100"
                ).fetchall()
            
            orders = []
            for r in rows:
                d = dict(r)
                d['created_at'] = datetime.fromisoformat(d['created_at']) if isinstance(d['created_at'], str) else d['created_at']
                orders.append(Order(**d))
            return orders
    
    def update_order_status(self, order_id: int, status: str):
        """Обновить статус заказа."""
        if status not in VALID_STATUSES:
            raise ValueError(f"Недопустимый статус: {status}")
        
        with self._get_connection() as conn:
            conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, int(order_id)))
    
    # ═══════════════════════════════════════════════════════════
    # USERS & STATS
    # ═══════════════════════════════════════════════════════════
    
    def save_user(self, user_id: int, username: str = None, full_name: str = None):
        """Сохранить пользователя."""
        with self._get_connection() as conn:
            conn.execute(
                """INSERT INTO users (id, username, full_name) VALUES (?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET username = ?, full_name = ?""",
                (int(user_id), username, full_name, username, full_name)
            )
    
    def get_users_count(self) -> int:
        """Количество пользователей."""
        with self._get_connection() as conn:
            return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    
    def get_stats(self) -> dict:
        """Статистика магазина."""
        with self._get_connection() as conn:
            users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            revenue = conn.execute(
                "SELECT COALESCE(SUM(total), 0) FROM orders WHERE status IN ('paid', 'shipped', 'completed')"
            ).fetchone()[0]
            products = conn.execute("SELECT COUNT(*) FROM products WHERE is_active = 1").fetchone()[0]
            
            return {"users": users, "orders": orders, "revenue": revenue, "products": products}


# Глобальный экземпляр
db = Database()
