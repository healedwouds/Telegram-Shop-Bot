<div align="center">

# 🛒 Telegram Shop Bot (aiogram 3.x)

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-orange.svg?style=for-the-badge&logo=telegram)](https://docs.aiogram.dev/)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

**A professional, production-ready Telegram e-commerce bot with built-in admin panel.**

[🇷🇺 Русский](#-описание-на-русском) | [🇬🇧 English](#-english-description)

---

</div>

## 🇬🇧 English Description

### 🌟 Features

#### For Users:
- 🛍 **Interactive Catalog** — Browse products by categories with images and descriptions.
- 🛒 **Smart Cart** — Add, edit quantity, or remove items easily.
- 📦 **Checkout Flow** — Step-by-step order placement (Phone, Address, Comments).
- 📋 **Order History** — Track the status of your previous orders.

#### For Administrators (`/admin`):
- 📊 **Real-time Statistics** — Total users, total orders, and total revenue.
- 📁 **Category Management** — Create, edit, or delete product categories.
- 📦 **Product Management** — Add products with photos, toggle availability, and set pricing.
- 🛒 **Order Processing** — View details and update order statuses (Paid, Shipped, etc.).

### 🚀 Getting Started

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   Create a `.env` file in the root directory:
   ```env
   BOT_TOKEN=your_bot_token_here
   ADMINS=12345678,98765432
   DB_PATH=shop.db
   ```

3. **Run the bot:**
   ```bash
   python -m shop_bot.bot
   ```

---

## 🇷🇺 Описание на русском

### 🌟 Возможности

#### Для пользователей:
- 🛍 **Интерактивный каталог** — просмотр товаров по категориям с фото и описанием.
- 🛒 **Умная корзина** — удобное добавление, изменение количества и удаление товаров.
- 📦 **Оформление заказа** — пошаговый процесс (телефон, адрес, комментарий).
- 📋 **История заказов** — просмотр статуса всех своих заказов.

#### Для администраторов (`/admin`):
- 📊 **Статистика в реальном времени** — количество пользователей, заказов и общая выручка.
- 📁 **Управление категориями** — создание, редактирование и удаление разделов.
- 📦 **Управление товарами** — добавление товаров с фото, управление наличием и ценами.
- 🛒 **Обработка заказов** — просмотр деталей и смена статусов (Оплачен, Отправлен и т.д.).

### 🚀 Запуск проекта

1. **Установка зависимостей:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Настройка окружения:**
   Создайте файл `.env` в корневой папке:
   ```env
   BOT_TOKEN=токен_вашего_бота
   ADMINS=ID_админов_через_запятую
   DB_PATH=shop.db
   ```

3. **Запуск бота:**
   ```bash
   python -m shop_bot.bot
   ```

---

### 📁 Project Structure / Структура проекта

```text
.
├── shop_bot/           # Main package / Основной пакет
│   ├── bot.py          # Entry point / Точка входа
│   ├── config.py       # Configuration / Настройки
│   ├── database.py     # SQLite Database / База данных
│   ├── keyboards.py    # UI Keyboards / Клавиатуры
│   ├── states.py       # FSM States / Состояния
│   └── handlers/       # Logic modules / Обработчики
├── .env                # Secrets / Секреты (not in git)
├── .gitignore          # Git ignore rules
├── requirements.txt    # Dependencies / Зависимости
└── LICENSE             # MIT License
```

### 🛠 Tech Stack / Технологии

- **aiogram 3.x** — asynchronous framework for Telegram Bot API.
- **SQLite** — lightweight embedded database.
- **FSM** — Finite State Machine for complex dialogues.
- **pydantic / dataclasses** — for structured data handling.

---

<div align="center">

**Author:** [@ketyl](https://t.me/ketyl)

Made with ❤️ for the Telegram community.

</div>
