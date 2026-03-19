"""
Обработчики пользовательских команд.
"""
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramBadRequest

from shop_bot.database import db
from shop_bot.keyboards import (
    main_menu_kb,
    categories_kb,
    products_kb,
    product_detail_kb,
    cart_kb,
    checkout_confirm_kb,
    orders_list_kb,
    order_detail_kb,
)
from shop_bot.states import CheckoutStates

logger = logging.getLogger(__name__)
router = Router(name="user")

STATUS_EMOJI = {
    "pending": "🕐",
    "paid": "💰",
    "shipped": "🚚",
    "completed": "✅",
    "cancelled": "❌",
}

STATUS_TEXT = {
    "pending": "Ожидает обработки",
    "paid": "Оплачен",
    "shipped": "Отправлен",
    "completed": "Завершён",
    "cancelled": "Отменён",
}


async def safe_edit(message: Message, text: str, reply_markup=None):
    """Безопасное редактирование сообщения (text или caption)."""
    try:
        # Если сообщение с фото — редактируем caption
        if message.photo:
            await message.edit_caption(caption=text, reply_markup=reply_markup)
        else:
            await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest as e:
        err = str(e).lower()
        # Игнорируем ошибки "не изменено" и "нет текста"
        if "not modified" not in err and "no text" not in err:
            raise


def build_product_text(product) -> str:
    """Текст карточки товара."""
    stock = f"✅ В наличии: {product.stock} шт." if product.stock > 0 else "❌ Нет в наличии"
    return (
        f"🏷 <b>{product.name}</b>\n\n"
        f"{product.description or ''}\n\n"
        f"💰 <b>{product.price:.0f} ₽</b>\n"
        f"{stock}"
    )


def build_cart_text(cart: list) -> str:
    """Текст корзины."""
    if not cart:
        return "🛒 Корзина пуста\n\nПерейдите в каталог, чтобы добавить товары!"
    
    total = sum(item.product.price * item.quantity for item in cart if item.product)
    
    lines = ["🛒 <b>Корзина</b>\n"]
    for item in cart:
        if item.product:
            subtotal = item.product.price * item.quantity
            lines.append(f"• {item.product.name} × {item.quantity} = {subtotal:.0f} ₽")
    
    lines.append(f"\n💰 <b>Итого: {total:.0f} ₽</b>")
    return "\n".join(lines)


def build_order_text(order, items: list) -> str:
    """Текст заказа."""
    status = f"{STATUS_EMOJI.get(order.status, '📦')} {STATUS_TEXT.get(order.status, order.status)}"
    
    lines = [
        f"📦 <b>Заказ #{order.id}</b>",
        "",
        f"📅 {order.created_at.strftime('%d.%m.%Y %H:%M')}",
        f"📊 {status}",
        "",
        "🛒 <b>Товары:</b>",
    ]
    
    for order_item, product in items:
        subtotal = order_item.price * order_item.quantity
        lines.append(f"  • {product.name} × {order_item.quantity} = {subtotal:.0f} ₽")
    
    lines.extend(["", f"💰 <b>Итого: {order.total:.0f} ₽</b>"])
    
    if order.phone:
        lines.append(f"📱 {order.phone}")
    if order.address:
        lines.append(f"📍 {order.address}")
    if order.comment:
        lines.append(f"💬 {order.comment}")
    
    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════
# COMMANDS
# ═══════════════════════════════════════════════════════════

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Команда /start."""
    await state.clear()
    
    db.save_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name
    )
    
    await message.answer(
        f"👋 Добро пожаловать, {message.from_user.first_name}!\n\n"
        "Выберите раздел в меню:",
        reply_markup=main_menu_kb()
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Команда /help."""
    await message.answer(
        "📖 <b>Справка</b>\n\n"
        "🛍 <b>Каталог</b> — товары по категориям\n"
        "🛒 <b>Корзина</b> — выбранные товары\n"
        "📦 <b>Мои заказы</b> — история заказов\n"
        "ℹ️ <b>О магазине</b> — контакты",
        reply_markup=main_menu_kb()
    )


# ═══════════════════════════════════════════════════════════
# MAIN MENU
# ═══════════════════════════════════════════════════════════

@router.message(F.text == "🛍 Каталог")
async def show_catalog(message: Message):
    """Каталог категорий."""
    categories = db.get_categories()
    
    if not categories:
        await message.answer("😔 Каталог пока пуст")
        return
    
    await message.answer("📁 <b>Категории:</b>", reply_markup=categories_kb(categories))


@router.message(F.text == "🛒 Корзина")
async def show_cart_message(message: Message):
    """Корзина из меню."""
    cart = db.get_cart(message.from_user.id)
    text = build_cart_text(cart)
    kb = cart_kb(cart) if cart else categories_kb(db.get_categories())
    await message.answer(text, reply_markup=kb)


@router.message(F.text == "📦 Мои заказы")
async def show_orders_message(message: Message):
    """Заказы пользователя."""
    orders = db.get_user_orders(message.from_user.id)
    
    if not orders:
        await message.answer("📦 У вас пока нет заказов", reply_markup=main_menu_kb())
        return
    
    await message.answer("📦 <b>Ваши заказы:</b>", reply_markup=orders_list_kb(orders))


@router.message(F.text == "ℹ️ О магазине")
async def show_about(message: Message):
    """О магазине."""
    await message.answer(
        "🏪 <b>О магазине</b>\n\n"
        "Качественные товары по доступным ценам.\n\n"
        "📞 @admin\n"
        "🕐 24/7\n"
        "🚚 Доставка по России\n\n"
        "Спасибо за выбор! ❤️",
        reply_markup=main_menu_kb()
    )


# ═══════════════════════════════════════════════════════════
# CATALOG
# ═══════════════════════════════════════════════════════════

@router.callback_query(F.data == "catalog")
async def callback_catalog(callback: CallbackQuery):
    """Каталог (callback)."""
    categories = db.get_categories()
    
    if not categories:
        await safe_edit(callback.message, "😔 Каталог пока пуст")
        await callback.answer()
        return
    
    await safe_edit(callback.message, "📁 <b>Категории:</b>", reply_markup=categories_kb(categories))
    await callback.answer()


@router.callback_query(F.data.startswith("category:"))
async def callback_category(callback: CallbackQuery):
    """Товары категории."""
    category_id = int(callback.data.split(":")[1])
    category = db.get_category(category_id)
    
    if not category:
        await callback.answer("Категория не найдена", show_alert=True)
        return
    
    products = db.get_products(category_id=category_id)
    
    if not products:
        text = f"📁 <b>{category.name}</b>\n\n😔 Товаров пока нет"
        await safe_edit(callback.message, text, reply_markup=categories_kb(db.get_categories()))
        await callback.answer()
        return
    
    desc = f"\n{category.description}" if category.description else ""
    text = f"📁 <b>{category.name}</b>{desc}\n\nВыберите товар:"
    
    await safe_edit(callback.message, text, reply_markup=products_kb(products, category_id))
    await callback.answer()


@router.callback_query(F.data.startswith("product:"))
async def callback_product(callback: CallbackQuery):
    """Карточка товара."""
    product_id = int(callback.data.split(":")[1])
    product = db.get_product(product_id)
    
    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return
    
    cart = db.get_cart(callback.from_user.id)
    in_cart = any(item.product_id == product_id for item in cart)
    text = build_product_text(product)
    
    if product.image_url:
        try:
            await callback.message.delete()
            await callback.message.answer_photo(
                photo=product.image_url,
                caption=text,
                reply_markup=product_detail_kb(product, in_cart)
            )
        except Exception:
            await safe_edit(callback.message, text, reply_markup=product_detail_kb(product, in_cart))
    else:
        await safe_edit(callback.message, text, reply_markup=product_detail_kb(product, in_cart))
    
    await callback.answer()


@router.callback_query(F.data == "out_of_stock")
async def callback_out_of_stock(callback: CallbackQuery):
    """Нет в наличии."""
    await callback.answer("😔 Товар закончился", show_alert=True)


# ═══════════════════════════════════════════════════════════
# CART
# ═══════════════════════════════════════════════════════════

@router.callback_query(F.data.startswith("add_cart:"))
async def callback_add_to_cart(callback: CallbackQuery):
    """Добавить в корзину."""
    product_id = int(callback.data.split(":")[1])
    product = db.get_product(product_id)
    
    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return
    
    if product.stock <= 0:
        await callback.answer("Товар закончился", show_alert=True)
        return
    
    db.add_to_cart(callback.from_user.id, product_id)
    await callback.answer(f"✅ {product.name} в корзине!")
    
    cart = db.get_cart(callback.from_user.id)
    in_cart = any(item.product_id == product_id for item in cart)
    text = build_product_text(product)
    
    await safe_edit(callback.message, text, reply_markup=product_detail_kb(product, in_cart))


@router.callback_query(F.data == "cart")
@router.callback_query(F.data == "go_cart")
async def callback_cart(callback: CallbackQuery):
    """Корзина (callback)."""
    cart = db.get_cart(callback.from_user.id)
    text = build_cart_text(cart)
    kb = cart_kb(cart) if cart else categories_kb(db.get_categories())
    
    await safe_edit(callback.message, text, reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith("cart_plus:"))
async def callback_cart_plus(callback: CallbackQuery):
    """Увеличить количество."""
    product_id = int(callback.data.split(":")[1])
    cart = db.get_cart(callback.from_user.id)
    
    for item in cart:
        if item.product_id == product_id and item.product:
            new_qty = item.quantity + 1
            if new_qty <= item.product.stock:
                db.update_cart_quantity(callback.from_user.id, product_id, new_qty)
                await callback.answer(f"Кол-во: {new_qty}")
            else:
                await callback.answer("Максимум", show_alert=True)
                return
            break
    
    cart = db.get_cart(callback.from_user.id)
    await safe_edit(callback.message, build_cart_text(cart), reply_markup=cart_kb(cart))


@router.callback_query(F.data.startswith("cart_minus:"))
async def callback_cart_minus(callback: CallbackQuery):
    """Уменьшить количество."""
    product_id = int(callback.data.split(":")[1])
    cart = db.get_cart(callback.from_user.id)
    
    for item in cart:
        if item.product_id == product_id:
            new_qty = item.quantity - 1
            db.update_cart_quantity(callback.from_user.id, product_id, new_qty)
            await callback.answer("Удалено" if new_qty <= 0 else f"Кол-во: {new_qty}")
            break
    
    cart = db.get_cart(callback.from_user.id)
    text = build_cart_text(cart)
    kb = cart_kb(cart) if cart else categories_kb(db.get_categories())
    await safe_edit(callback.message, text, reply_markup=kb)


@router.callback_query(F.data.startswith("cart_remove:"))
async def callback_cart_remove(callback: CallbackQuery):
    """Удалить из корзины."""
    product_id = int(callback.data.split(":")[1])
    db.remove_from_cart(callback.from_user.id, product_id)
    await callback.answer("🗑 Удалено")
    
    cart = db.get_cart(callback.from_user.id)
    text = build_cart_text(cart)
    kb = cart_kb(cart) if cart else categories_kb(db.get_categories())
    await safe_edit(callback.message, text, reply_markup=kb)


@router.callback_query(F.data == "cart_clear")
async def callback_cart_clear(callback: CallbackQuery):
    """Очистить корзину."""
    db.clear_cart(callback.from_user.id)
    await callback.answer("🗑 Очищено")
    
    text = build_cart_text([])
    await safe_edit(callback.message, text, reply_markup=categories_kb(db.get_categories()))


# ═══════════════════════════════════════════════════════════
# CHECKOUT
# ═══════════════════════════════════════════════════════════

@router.callback_query(F.data == "checkout")
async def callback_checkout(callback: CallbackQuery, state: FSMContext):
    """Начало оформления."""
    cart = db.get_cart(callback.from_user.id)
    
    if not cart:
        await callback.answer("Корзина пуста", show_alert=True)
        return
    
    await state.set_state(CheckoutStates.phone)
    await safe_edit(callback.message, "📱 <b>Оформление</b>\n\nВведите номер телефона:")
    await callback.answer()


@router.message(CheckoutStates.phone)
async def process_phone(message: Message, state: FSMContext):
    """Телефон."""
    phone = message.text.strip()
    
    if len(phone) < 10:
        await message.answer("❌ Введите корректный номер")
        return
    
    await state.update_data(phone=phone)
    await state.set_state(CheckoutStates.address)
    await message.answer("📍 Введите адрес доставки:")


@router.message(CheckoutStates.address)
async def process_address(message: Message, state: FSMContext):
    """Адрес."""
    address = message.text.strip()
    
    if len(address) < 10:
        await message.answer("❌ Введите полный адрес")
        return
    
    await state.update_data(address=address)
    await state.set_state(CheckoutStates.comment)
    await message.answer("💬 Комментарий (или «-» чтобы пропустить):")


@router.message(CheckoutStates.comment)
async def process_comment(message: Message, state: FSMContext):
    """Комментарий и подтверждение."""
    comment = "" if message.text.strip() == "-" else message.text.strip()
    await state.update_data(comment=comment)
    data = await state.get_data()
    
    cart = db.get_cart(message.from_user.id)
    total = sum(item.product.price * item.quantity for item in cart if item.product)
    
    lines = ["📋 <b>Проверьте заказ:</b>\n"]
    for item in cart:
        if item.product:
            subtotal = item.product.price * item.quantity
            lines.append(f"• {item.product.name} × {item.quantity} = {subtotal:.0f} ₽")
    
    lines.extend([
        f"\n💰 <b>Итого: {total:.0f} ₽</b>",
        f"\n📱 {data['phone']}",
        f"📍 {data['address']}",
    ])
    if comment:
        lines.append(f"💬 {comment}")
    
    await state.set_state(CheckoutStates.confirm)
    await message.answer("\n".join(lines), reply_markup=checkout_confirm_kb())


@router.callback_query(F.data == "confirm_order", CheckoutStates.confirm)
async def callback_confirm_order(callback: CallbackQuery, state: FSMContext):
    """Подтверждение заказа."""
    data = await state.get_data()
    
    order_id = db.create_order(
        user_id=callback.from_user.id,
        phone=data.get("phone", ""),
        address=data.get("address", ""),
        comment=data.get("comment", "")
    )
    
    if not order_id:
        await callback.answer("Ошибка", show_alert=True)
        return
    
    await state.clear()
    await safe_edit(
        callback.message,
        f"✅ <b>Заказ #{order_id} оформлен!</b>\n\n"
        "Мы свяжемся с вами для подтверждения.\n\n"
        "Спасибо! ❤️"
    )
    await callback.answer("Заказ оформлен!")


# ═══════════════════════════════════════════════════════════
# ORDERS
# ═══════════════════════════════════════════════════════════

@router.callback_query(F.data == "my_orders")
async def callback_my_orders(callback: CallbackQuery):
    """Список заказов."""
    orders = db.get_user_orders(callback.from_user.id)
    
    if not orders:
        await safe_edit(callback.message, "📦 У вас пока нет заказов")
        await callback.answer()
        return
    
    await safe_edit(callback.message, "📦 <b>Ваши заказы:</b>", reply_markup=orders_list_kb(orders))
    await callback.answer()


@router.callback_query(F.data.startswith("order:"))
async def callback_order_detail(callback: CallbackQuery):
    """Детали заказа."""
    order_id = int(callback.data.split(":")[1])
    order = db.get_order(order_id)
    
    if not order or order.user_id != callback.from_user.id:
        await callback.answer("Заказ не найден", show_alert=True)
        return
    
    items = db.get_order_items(order_id)
    text = build_order_text(order, items)
    
    await safe_edit(callback.message, text, reply_markup=order_detail_kb(order_id))
    await callback.answer()


# ═══════════════════════════════════════════════════════════
# CANCEL
# ═══════════════════════════════════════════════════════════

@router.callback_query(F.data == "cancel")
async def callback_cancel(callback: CallbackQuery, state: FSMContext):
    """Отмена действия."""
    await state.clear()
    await safe_edit(callback.message, "❌ Отменено")
    await callback.answer()
