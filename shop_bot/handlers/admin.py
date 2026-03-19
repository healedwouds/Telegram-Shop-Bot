"""
Обработчики админ-панели.
"""
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramBadRequest

from shop_bot.config import config
from shop_bot.database import db
from shop_bot.keyboards import (
    admin_menu_kb,
    admin_categories_kb,
    admin_products_kb,
    admin_product_kb,
    admin_orders_kb,
    admin_order_status_kb,
    cancel_kb,
    back_to_admin_kb,
    categories_kb,
)
from shop_bot.states import AdminCategoryStates, AdminProductStates

logger = logging.getLogger(__name__)
router = Router(name="admin")

STATUS_EMOJI = {
    "pending": "🕐",
    "paid": "💰",
    "shipped": "🚚",
    "completed": "✅",
    "cancelled": "❌",
}

STATUS_TEXT = {
    "pending": "Ожидает",
    "paid": "Оплачен",
    "shipped": "Отправлен",
    "completed": "Завершён",
    "cancelled": "Отменён",
}


def is_admin(user_id: int) -> bool:
    """Проверка прав администратора."""
    return user_id in config.admins


async def safe_edit_text(message: Message, text: str, reply_markup=None):
    """Безопасное редактирование сообщения с обработкой ошибки 'message is not modified'."""
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise


def build_order_text(order, items: list) -> str:
    """Формирование текста заказа."""
    status = f"{STATUS_EMOJI.get(order.status, '📦')} {STATUS_TEXT.get(order.status, order.status)}"
    
    lines = [
        f"📦 <b>Заказ #{order.id}</b>",
        "",
        f"👤 User ID: <code>{order.user_id}</code>",
        f"📅 {order.created_at.strftime('%d.%m.%Y %H:%M')}",
        f"📊 Статус: {status}",
        "",
        "🛒 <b>Товары:</b>",
    ]
    
    for order_item, product in items:
        subtotal = order_item.price * order_item.quantity
        lines.append(f"  • {product.name} × {order_item.quantity} = {subtotal:.0f} ₽")
    
    lines.extend([
        "",
        f"💰 <b>Итого: {order.total:.0f} ₽</b>",
    ])
    
    if order.phone:
        lines.append(f"📱 {order.phone}")
    if order.address:
        lines.append(f"📍 {order.address}")
    if order.comment:
        lines.append(f"💬 {order.comment}")
    
    return "\n".join(lines)


def build_product_text(product, category) -> str:
    """Формирование текста карточки товара."""
    status = "✅ Активен" if product.is_active else "❌ Скрыт"
    cat_name = category.name if category else "—"
    
    return (
        f"📦 <b>{product.name}</b>\n\n"
        f"📁 Категория: {cat_name}\n"
        f"💰 Цена: {product.price:.0f} ₽\n"
        f"📊 Остаток: {product.stock} шт.\n"
        f"📌 Статус: {status}\n\n"
        f"📝 {product.description or '—'}"
    )


# ═══════════════════════════════════════════════════════════
# ADMIN COMMAND
# ═══════════════════════════════════════════════════════════

@router.message(Command("admin"))
async def cmd_admin(message: Message):
    """Вход в админ-панель."""
    if not is_admin(message.from_user.id):
        await message.answer("⛔️ Доступ запрещён")
        return
    
    await message.answer(
        "🔐 <b>Админ-панель</b>\n\nВыберите раздел:",
        reply_markup=admin_menu_kb()
    )


@router.callback_query(F.data == "admin")
async def callback_admin(callback: CallbackQuery, state: FSMContext):
    """Возврат в админ-панель."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await state.clear()
    await safe_edit_text(
        callback.message,
        "🔐 <b>Админ-панель</b>\n\nВыберите раздел:",
        reply_markup=admin_menu_kb()
    )
    await callback.answer()


# ═══════════════════════════════════════════════════════════
# STATISTICS
# ═══════════════════════════════════════════════════════════

@router.callback_query(F.data == "admin_stats")
async def callback_admin_stats(callback: CallbackQuery):
    """Статистика магазина."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    stats = db.get_stats()
    
    text = (
        "📊 <b>Статистика</b>\n\n"
        f"👥 Пользователей: {stats['users']}\n"
        f"📦 Заказов: {stats['orders']}\n"
        f"💰 Выручка: {stats['revenue']:.0f} ₽\n"
        f"🏷 Товаров: {stats['products']}"
    )
    
    await safe_edit_text(callback.message, text, reply_markup=back_to_admin_kb())
    await callback.answer()


# ═══════════════════════════════════════════════════════════
# CATEGORIES
# ═══════════════════════════════════════════════════════════

@router.callback_query(F.data == "admin_categories")
async def callback_admin_categories(callback: CallbackQuery):
    """Список категорий."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    categories = db.get_categories()
    text = f"📁 <b>Категории</b>\n\nВсего: {len(categories)}"
    
    await safe_edit_text(callback.message, text, reply_markup=admin_categories_kb(categories))
    await callback.answer()


@router.callback_query(F.data == "admin_add_category")
async def callback_add_category(callback: CallbackQuery, state: FSMContext):
    """Добавление категории."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await state.set_state(AdminCategoryStates.name)
    await safe_edit_text(
        callback.message,
        "📁 <b>Новая категория</b>\n\nВведите название:",
        reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(AdminCategoryStates.name)
async def process_category_name(message: Message, state: FSMContext):
    """Название категории."""
    if not is_admin(message.from_user.id):
        return
    
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("❌ Слишком короткое название")
        return
    
    await state.update_data(name=name)
    await state.set_state(AdminCategoryStates.description)
    await message.answer(
        "📝 Введите описание (или «-» чтобы пропустить):",
        reply_markup=cancel_kb()
    )


@router.message(AdminCategoryStates.description)
async def process_category_description(message: Message, state: FSMContext):
    """Описание категории."""
    if not is_admin(message.from_user.id):
        return
    
    description = "" if message.text.strip() == "-" else message.text.strip()
    data = await state.get_data()
    
    category_id = db.add_category(data["name"], description)
    await state.clear()
    
    await message.answer(
        f"✅ Категория «{data['name']}» создана (ID: {category_id})",
        reply_markup=back_to_admin_kb()
    )


@router.callback_query(F.data.startswith("admin_del_cat:"))
async def callback_delete_category(callback: CallbackQuery):
    """Удаление категории."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    category_id = int(callback.data.split(":")[1])
    category = db.get_category(category_id)
    
    if not category:
        await callback.answer("Категория не найдена", show_alert=True)
        return
    
    products = db.get_products(category_id=category_id, active_only=False)
    if products:
        await callback.answer(f"В категории {len(products)} товаров!", show_alert=True)
        return
    
    db.delete_category(category_id)
    await callback.answer(f"✅ «{category.name}» удалена")
    
    categories = db.get_categories()
    await safe_edit_text(
        callback.message,
        f"📁 <b>Категории</b>\n\nВсего: {len(categories)}",
        reply_markup=admin_categories_kb(categories)
    )


# ═══════════════════════════════════════════════════════════
# PRODUCTS
# ═══════════════════════════════════════════════════════════

@router.callback_query(F.data == "admin_products")
async def callback_admin_products(callback: CallbackQuery):
    """Список товаров."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    products = db.get_products(active_only=False)
    text = f"📦 <b>Товары</b>\n\nВсего: {len(products)}"
    
    await safe_edit_text(callback.message, text, reply_markup=admin_products_kb(products))
    await callback.answer()


@router.callback_query(F.data == "admin_add_product")
async def callback_add_product(callback: CallbackQuery, state: FSMContext):
    """Добавление товара."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    categories = db.get_categories()
    if not categories:
        await callback.answer("Сначала создайте категорию!", show_alert=True)
        return
    
    await state.set_state(AdminProductStates.category)
    await safe_edit_text(
        callback.message,
        "📦 <b>Новый товар</b>\n\nВыберите категорию:",
        reply_markup=categories_kb(categories)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("category:"), AdminProductStates.category)
async def process_product_category(callback: CallbackQuery, state: FSMContext):
    """Выбор категории товара."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    category_id = int(callback.data.split(":")[1])
    await state.update_data(category_id=category_id)
    await state.set_state(AdminProductStates.name)
    
    await safe_edit_text(
        callback.message,
        "📦 <b>Новый товар</b>\n\nВведите название:",
        reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(AdminProductStates.name)
async def process_product_name(message: Message, state: FSMContext):
    """Название товара."""
    if not is_admin(message.from_user.id):
        return
    
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("❌ Слишком короткое название")
        return
    
    await state.update_data(name=name)
    await state.set_state(AdminProductStates.description)
    await message.answer("📝 Введите описание:", reply_markup=cancel_kb())


@router.message(AdminProductStates.description)
async def process_product_description(message: Message, state: FSMContext):
    """Описание товара."""
    if not is_admin(message.from_user.id):
        return
    
    await state.update_data(description=message.text.strip())
    await state.set_state(AdminProductStates.price)
    await message.answer("💰 Введите цену:", reply_markup=cancel_kb())


@router.message(AdminProductStates.price)
async def process_product_price(message: Message, state: FSMContext):
    """Цена товара."""
    if not is_admin(message.from_user.id):
        return
    
    try:
        price = float(message.text.strip().replace(",", "."))
        if price <= 0:
            raise ValueError()
    except ValueError:
        await message.answer("❌ Введите положительное число")
        return
    
    await state.update_data(price=price)
    await state.set_state(AdminProductStates.stock)
    await message.answer("📦 Количество на складе:", reply_markup=cancel_kb())


@router.message(AdminProductStates.stock)
async def process_product_stock(message: Message, state: FSMContext):
    """Количество товара."""
    if not is_admin(message.from_user.id):
        return
    
    try:
        stock = int(message.text.strip())
        if stock < 0:
            raise ValueError()
    except ValueError:
        await message.answer("❌ Введите целое число ≥ 0")
        return
    
    await state.update_data(stock=stock)
    await state.set_state(AdminProductStates.image)
    await message.answer("🖼 Отправьте фото или «-» чтобы пропустить:", reply_markup=cancel_kb())


@router.message(AdminProductStates.image, F.photo)
async def process_product_image_photo(message: Message, state: FSMContext):
    """Фото товара."""
    if not is_admin(message.from_user.id):
        return
    
    file_id = message.photo[-1].file_id
    data = await state.get_data()
    
    product_id = db.add_product(
        category_id=data["category_id"],
        name=data["name"],
        description=data["description"],
        price=data["price"],
        stock=data["stock"],
        image_url=file_id
    )
    
    await state.clear()
    await message.answer(
        f"✅ Товар «{data['name']}» создан (ID: {product_id})",
        reply_markup=back_to_admin_kb()
    )


@router.message(AdminProductStates.image, F.text)
async def process_product_image_skip(message: Message, state: FSMContext):
    """Пропуск фото."""
    if not is_admin(message.from_user.id):
        return
    
    data = await state.get_data()
    
    product_id = db.add_product(
        category_id=data["category_id"],
        name=data["name"],
        description=data["description"],
        price=data["price"],
        stock=data["stock"],
        image_url=None
    )
    
    await state.clear()
    await message.answer(
        f"✅ Товар «{data['name']}» создан (ID: {product_id})",
        reply_markup=back_to_admin_kb()
    )


@router.callback_query(F.data.startswith("admin_prod:"))
async def callback_admin_product(callback: CallbackQuery):
    """Карточка товара."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    product_id = int(callback.data.split(":")[1])
    product = db.get_product(product_id)
    
    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return
    
    category = db.get_category(product.category_id)
    text = build_product_text(product, category)
    
    await safe_edit_text(callback.message, text, reply_markup=admin_product_kb(product))
    await callback.answer()


@router.callback_query(F.data.startswith("admin_toggle_prod:"))
async def callback_toggle_product(callback: CallbackQuery):
    """Переключение активности товара."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    product_id = int(callback.data.split(":")[1])
    product = db.get_product(product_id)
    
    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return
    
    new_status = not product.is_active
    db.update_product(product_id, is_active=new_status)
    
    await callback.answer(f"{'✅ Активирован' if new_status else '❌ Скрыт'}")
    
    product = db.get_product(product_id)
    category = db.get_category(product.category_id)
    text = build_product_text(product, category)
    
    await safe_edit_text(callback.message, text, reply_markup=admin_product_kb(product))


@router.callback_query(F.data.startswith("admin_del_prod:"))
async def callback_delete_product(callback: CallbackQuery):
    """Удаление товара."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    product_id = int(callback.data.split(":")[1])
    product = db.get_product(product_id)
    
    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return
    
    db.delete_product(product_id)
    await callback.answer(f"✅ «{product.name}» удалён")
    
    products = db.get_products(active_only=False)
    await safe_edit_text(
        callback.message,
        f"📦 <b>Товары</b>\n\nВсего: {len(products)}",
        reply_markup=admin_products_kb(products)
    )


# ═══════════════════════════════════════════════════════════
# ORDERS
# ═══════════════════════════════════════════════════════════

@router.callback_query(F.data == "admin_orders")
async def callback_admin_orders(callback: CallbackQuery):
    """Список заказов."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    orders = db.get_all_orders()
    text = f"🛒 <b>Заказы</b>\n\nВсего: {len(orders)}"
    
    await safe_edit_text(callback.message, text, reply_markup=admin_orders_kb(orders))
    await callback.answer()


@router.callback_query(F.data.startswith("admin_order:"))
async def callback_admin_order(callback: CallbackQuery):
    """Карточка заказа."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    order_id = int(callback.data.split(":")[1])
    order = db.get_order(order_id)
    
    if not order:
        await callback.answer("Заказ не найден", show_alert=True)
        return
    
    items = db.get_order_items(order_id)
    text = build_order_text(order, items)
    
    await safe_edit_text(callback.message, text, reply_markup=admin_order_status_kb(order_id))
    await callback.answer()


@router.callback_query(F.data.startswith("admin_set_status:"))
async def callback_set_order_status(callback: CallbackQuery):
    """Изменение статуса заказа."""
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    parts = callback.data.split(":")
    order_id = int(parts[1])
    new_status = parts[2]
    
    order = db.get_order(order_id)
    if order and order.status == new_status:
        await callback.answer("Статус уже установлен")
        return
    
    db.update_order_status(order_id, new_status)
    
    status_name = STATUS_TEXT.get(new_status, new_status)
    await callback.answer(f"✅ Статус: {status_name}")
    
    order = db.get_order(order_id)
    items = db.get_order_items(order_id)
    text = build_order_text(order, items)
    
    await safe_edit_text(callback.message, text, reply_markup=admin_order_status_kb(order_id))
