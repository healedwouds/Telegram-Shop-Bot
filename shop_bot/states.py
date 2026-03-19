"""
FSM состояния для бота.
"""
from aiogram.fsm.state import State, StatesGroup


class CheckoutStates(StatesGroup):
    """Состояния оформления заказа."""
    phone = State()
    address = State()
    comment = State()
    confirm = State()


class AdminCategoryStates(StatesGroup):
    """Состояния добавления/редактирования категории."""
    name = State()
    description = State()


class AdminProductStates(StatesGroup):
    """Состояния добавления/редактирования товара."""
    category = State()
    name = State()
    description = State()
    price = State()
    stock = State()
    image = State()
