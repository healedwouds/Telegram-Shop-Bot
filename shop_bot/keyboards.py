"""
Клавиатуры для бота интернет-магазина.
Production-ready версия с валидацией и защитой.
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from typing import Optional

from shop_bot.database import Category, Product, CartItem, Order

# Константы
MAX_CALLBACK_DATA_LENGTH = 64
STATUS_EMOJI = {
    "pending": "🕐",
    "paid": "💰", 
    "shipped": "🚚",
    "completed": "✅",
    "cancelled": "❌",
}


def _truncate_text(text: str, max_len: int = 30) -> str:
    """Обрезает текст для кнопки."""
    return text[:max_len-1] + "…" if len(text) > max_len else text


# ═══════════════════════════════════════════════════════════
# USER KEYBOARDS
# ═══════════════════════════════════════════════════════════

def main_menu_kb() -> ReplyKeyboardMarkup:
    """Главное меню."""
    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="🛍 Каталог"), KeyboardButton(text="🛒 Корзина"))
    builder.row(KeyboardButton(text="📦 Мои заказы"), KeyboardButton(text="ℹ️ О магазине"))
    return builder.as_markup(resize_keyboard=True)


def categories_kb(categories: list[Category]) -> InlineKeyboardMarkup:
    """Категории товаров."""
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.row(InlineKeyboardButton(
            text=f"📁 {_truncate_text(cat.name)}",
            callback_data=f"category:{cat.id}"
        ))
    return builder.as_markup()


def products_kb(products: list[Product], category_id: int) -> InlineKeyboardMarkup:
    """Товары категории."""
    builder = InlineKeyboardBuilder()
    for p in products:
        emoji = "✅" if p.stock > 0 else "❌"
        name = _truncate_text(p.name, 20)
        builder.row(InlineKeyboardButton(
            text=f"{emoji} {name} — {p.price:.0f} ₽",
            callback_data=f"product:{p.id}"
        ))
    builder.row(InlineKeyboardButton(text="⬅️ Категории", callback_data="catalog"))
    return builder.as_markup()


def product_detail_kb(product: Product, in_cart: bool = False) -> InlineKeyboardMarkup:
    """Карточка товара."""
    builder = InlineKeyboardBuilder()
    
    if product.stock > 0:
        if in_cart:
            builder.row(InlineKeyboardButton(text="✅ В корзине", callback_data="go_cart"))
        else:
            builder.row(InlineKeyboardButton(text="🛒 В корзину", callback_data=f"add_cart:{product.id}"))
    else:
        builder.row(InlineKeyboardButton(text="❌ Нет в наличии", callback_data="out_of_stock"))
    
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"category:{product.category_id}"))
    return builder.as_markup()


def cart_kb(cart_items: list[CartItem]) -> InlineKeyboardMarkup:
    """Корзина."""
    builder = InlineKeyboardBuilder()
    
    for item in cart_items:
        if item.product:
            name = _truncate_text(item.product.name, 15)
            builder.row(
                InlineKeyboardButton(text="➖", callback_data=f"cart_minus:{item.product_id}"),
                InlineKeyboardButton(text=f"{name} ×{item.quantity}", callback_data=f"product:{item.product_id}"),
                InlineKeyboardButton(text="➕", callback_data=f"cart_plus:{item.product_id}"),
            )
    
    if cart_items:
        builder.row(InlineKeyboardButton(text="🗑 Очистить", callback_data="cart_clear"))
        builder.row(InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout"))
    
    builder.row(InlineKeyboardButton(text="🛍 Каталог", callback_data="catalog"))
    return builder.as_markup()


def checkout_confirm_kb() -> InlineKeyboardMarkup:
    """Подтверждение заказа."""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_order"))
    builder.row(InlineKeyboardButton(text="⬅️ Корзина", callback_data="cart"))
    return builder.as_markup()


def order_detail_kb(order_id: int) -> InlineKeyboardMarkup:
    """Детали заказа пользователя."""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Мои заказы", callback_data="my_orders"))
    return builder.as_markup()


def orders_list_kb(orders: list[Order]) -> InlineKeyboardMarkup:
    """Список заказов пользователя."""
    builder = InlineKeyboardBuilder()
    
    for order in orders[:10]:
        emoji = STATUS_EMOJI.get(order.status, "📦")
        builder.row(InlineKeyboardButton(
            text=f"{emoji} #{order.id} — {order.total:.0f} ₽",
            callback_data=f"order:{order.id}"
        ))
    
    builder.row(InlineKeyboardButton(text="🛍 Каталог", callback_data="catalog"))
    return builder.as_markup()


# ═══════════════════════════════════════════════════════════
# ADMIN KEYBOARDS
# ═══════════════════════════════════════════════════════════

def admin_menu_kb() -> InlineKeyboardMarkup:
    """Админ-панель."""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats"))
    builder.row(
        InlineKeyboardButton(text="📁 Категории", callback_data="admin_categories"),
        InlineKeyboardButton(text="📦 Товары", callback_data="admin_products"),
    )
    builder.row(InlineKeyboardButton(text="🛒 Заказы", callback_data="admin_orders"))
    builder.row(InlineKeyboardButton(text="➕ Категория", callback_data="admin_add_category"))
    builder.row(InlineKeyboardButton(text="➕ Товар", callback_data="admin_add_product"))
    return builder.as_markup()


def admin_categories_kb(categories: list[Category]) -> InlineKeyboardMarkup:
    """Админ: категории."""
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.row(
            InlineKeyboardButton(text=f"📁 {_truncate_text(cat.name, 20)}", callback_data=f"admin_cat:{cat.id}"),
            InlineKeyboardButton(text="🗑", callback_data=f"admin_del_cat:{cat.id}"),
        )
    builder.row(InlineKeyboardButton(text="➕ Добавить", callback_data="admin_add_category"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin"))
    return builder.as_markup()


def admin_products_kb(products: list[Product]) -> InlineKeyboardMarkup:
    """Админ: товары."""
    builder = InlineKeyboardBuilder()
    for p in products[:15]:
        status = "✅" if p.is_active else "❌"
        name = _truncate_text(p.name, 18)
        builder.row(InlineKeyboardButton(
            text=f"{status} {name} — {p.price:.0f} ₽",
            callback_data=f"admin_prod:{p.id}"
        ))
    builder.row(InlineKeyboardButton(text="➕ Добавить", callback_data="admin_add_product"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin"))
    return builder.as_markup()


def admin_product_kb(product: Product) -> InlineKeyboardMarkup:
    """Админ: управление товаром."""
    builder = InlineKeyboardBuilder()
    
    toggle = "❌ Скрыть" if product.is_active else "✅ Показать"
    builder.row(InlineKeyboardButton(text=toggle, callback_data=f"admin_toggle_prod:{product.id}"))
    builder.row(InlineKeyboardButton(text="🗑 Удалить", callback_data=f"admin_del_prod:{product.id}"))
    builder.row(InlineKeyboardButton(text="⬅️ Товары", callback_data="admin_products"))
    return builder.as_markup()


def admin_orders_kb(orders: list[Order]) -> InlineKeyboardMarkup:
    """Админ: заказы."""
    builder = InlineKeyboardBuilder()
    
    for order in orders[:15]:
        emoji = STATUS_EMOJI.get(order.status, "📦")
        builder.row(InlineKeyboardButton(
            text=f"{emoji} #{order.id} | {order.total:.0f} ₽",
            callback_data=f"admin_order:{order.id}"
        ))
    
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin"))
    return builder.as_markup()


def admin_order_status_kb(order_id: int) -> InlineKeyboardMarkup:
    """Админ: статус заказа."""
    builder = InlineKeyboardBuilder()
    
    statuses = [
        ("🕐 Ожидает", "pending"),
        ("💰 Оплачен", "paid"),
        ("🚚 Отправлен", "shipped"),
        ("✅ Завершён", "completed"),
        ("❌ Отменён", "cancelled"),
    ]
    
    for text, status in statuses:
        builder.row(InlineKeyboardButton(text=text, callback_data=f"admin_set_status:{order_id}:{status}"))
    
    builder.row(InlineKeyboardButton(text="⬅️ К заказам", callback_data="admin_orders"))
    return builder.as_markup()


def cancel_kb() -> InlineKeyboardMarkup:
    """Кнопка отмены."""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="❌ Отмена", callback_data="admin"))
    return builder.as_markup()


def back_to_admin_kb() -> InlineKeyboardMarkup:
    """Возврат в админку."""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Админ-панель", callback_data="admin"))
    return builder.as_markup()
