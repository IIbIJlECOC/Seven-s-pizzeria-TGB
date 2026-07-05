import logging
from typing import Dict, List
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Конфигурация бота
API_TOKEN = "YOUR_BOT_TOKEN_HERE"  # Замените на ваш токен

# Инициализация бота и диспетчера
bot = Bot(token=API_TOKEN, default=DefaultBotProperties(parse_mode='HTML'))
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Модель данных для пицц
class Pizza:
    def __init__(self, id: int, name: str, description: str, price: float, image_url: str = None):
        self.id = id
        self.name = name
        self.description = description
        self.price = price
        self.image_url = image_url

# Модель данных для корзины
class CartItem:
    def __init__(self, pizza_id: int, pizza_name: str, quantity: int, price: float):
        self.pizza_id = pizza_id
        self.pizza_name = pizza_name
        self.quantity = quantity
        self.price = price
        self.total_price = price * quantity

# Список пицц
PIZZAS = [
    Pizza(1, "Маргарита", "Томатный соус, моцарелла, базилик", 450.0, "https://example.com/margarita.jpg"),
    Pizza(2, "Пепперони", "Томатный соус, моцарелла, пепперони", 520.0, "https://example.com/pepperoni.jpg"),
    Pizza(3, "Гавайская", "Томатный соус, моцарелла, ветчина, ананас", 480.0, "https://example.com/hawaiian.jpg"),
    Pizza(4, "Четыре сыра", "Смешанные сыры, сливочный соус", 550.0, "https://example.com/four_cheeses.jpg"),
    Pizza(5, "Вегетарианская", "Томатный соус, моцарелла, овощи", 420.0, "https://example.com/vegetarian.jpg"),
    Pizza(6, "Мясная", "Томатный соус, моцарелла, ветчина, бекон, грибы", 580.0, "https://example.com/meat.jpg")
]

# Состояния
class OrderStates(StatesGroup):
    choosing_pizza = State()
    confirming_order = State()

# Хранение корзины пользователей
user_carts: Dict[int, List[CartItem]] = {}

# Команда /start
@dp.message(Command("start"))
async def start_command(message: Message):
    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="🍕 Меню", callback_data="show_menu")
    keyboard.button(text="🛒 Корзина", callback_data="show_cart")
    keyboard.button(text="📦 Оформить заказ", callback_data="checkout")
    keyboard.adjust(1)

    await message.answer(
        "Добро пожаловать в <b>Seven's pizzeria</b>! 🍕\n\n"
        "Выберите действие:",
        reply_markup=keyboard.as_markup()
    )

# Показать меню
@dp.callback_query(F.data == "show_menu")
async def show_menu(callback: CallbackQuery):
    keyboard = InlineKeyboardBuilder()

    for pizza in PIZZAS:
        button_text = f"{pizza.name} - {pizza.price}₽"
        keyboard.button(text=button_text, callback_data=f"add_to_cart_{pizza.id}")

    keyboard.button(text="⬅ Назад", callback_data="back_to_main")
    keyboard.adjust(1)

    await callback.message.edit_text(
        "<b>Наше меню:</b>",
        reply_markup=keyboard.as_markup()
    )
    await callback.answer()

# Добавить в корзину
@dp.callback_query(F.data.startswith("add_to_cart_"))
async def add_to_cart(callback: CallbackQuery):
    pizza_id = int(callback.data.split("_")[-1])

    # Находим пиццу по ID
    pizza = next((p for p in PIZZAS if p.id == pizza_id), None)
    if not pizza:
        await callback.answer("Пицца не найдена!", show_alert=True)
        return

    # Добавляем в корзину
    user_id = callback.from_user.id

    if user_id not in user_carts:
        user_carts[user_id] = []

    # Проверяем, есть ли уже такая пицца в корзине
    existing_item = next((item for item in user_carts[user_id] if item.pizza_id == pizza_id), None)

    if existing_item:
        existing_item.quantity += 1
        existing_item.total_price = existing_item.price * existing_item.quantity
    else:
        cart_item = CartItem(pizza.id, pizza.name, 1, pizza.price)
        user_carts[user_id].append(cart_item)

    await callback.message.edit_text(
        f"✅ Пицца <b>{pizza.name}</b> добавлена в корзину!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🛒 Показать корзину", callback_data="show_cart")],
            [InlineKeyboardButton(text="⬅ Назад к меню", callback_data="show_menu")]
        ])
    )
    await callback.answer()

# Показать корзину
@dp.callback_query(F.data == "show_cart")
async def show_cart(callback: CallbackQuery):
    user_id = callback.from_user.id

    if user_id not in user_carts or not user_carts[user_id]:
        await callback.message.edit_text(
            "<b>Ваша корзина пуста</b> 🥺\n\n"
            "Добавьте пиццы в корзину из меню!",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🍕 Меню", callback_data="show_menu")],
                [InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main")]
            ])
        )
        await callback.answer()
        return

    cart_items = user_carts[user_id]
    total_sum = sum(item.total_price for item in cart_items)

    # Формируем текст корзины
    cart_text = "<b>Ваша корзина:</b>\n\n"
    for item in cart_items:
        cart_text += f"🍕 {item.pizza_name}\n"
        cart_text += f"Количество: {item.quantity} шт.\n"
        cart_text += f"Цена: {item.price}₽ × {item.quantity} = {item.total_price}₽\n\n"

    cart_text += f"<b>Итого: {total_sum}₽</b>"

    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="✅ Оформить заказ", callback_data="checkout")
    keyboard.button(text="🗑️ Очистить корзину", callback_data="clear_cart")
    keyboard.button(text="⬅ Назад", callback_data="back_to_main")
    keyboard.adjust(1)

    await callback.message.edit_text(
        cart_text,
        reply_markup=keyboard.as_markup()
    )
    await callback.answer()

# Очистить корзину
@dp.callback_query(F.data == "clear_cart")
async def clear_cart(callback: CallbackQuery):
    user_id = callback.from_user.id

    if user_id in user_carts:
        user_carts[user_id] = []

    await callback.message.edit_text(
        "<b>Корзина очищена!</b> 🧹",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🍕 Меню", callback_data="show_menu")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main")]
        ])
    )
    await callback.answer()

# Оформить заказ
@dp.callback_query(F.data == "checkout")
async def checkout(callback: CallbackQuery):
    user_id = callback.from_user.id

    if user_id not in user_carts or not user_carts[user_id]:
        await callback.message.edit_text(
            "<b>Ваша корзина пуста</b> 🥺\n\n"
            "Добавьте пиццы в корзину из меню!",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🍕 Меню", callback_data="show_menu")],
                [InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main")]
            ])
        )
        await callback.answer()
        return

    cart_items = user_carts[user_id]
    total_sum = sum(item.total_price for item in cart_items)

    # Формируем текст заказа
    order_text = "<b>Подтверждение заказа:</b>\n\n"
    for item in cart_items:
        order_text += f"🍕 {item.pizza_name} - {item.quantity} шт. = {item.total_price}₽\n"

    order_text += f"\n<b>Итого: {total_sum}₽</b>\n\n"
    order_text += "Заказ будет оформлен после подтверждения!"

    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="✅ Подтвердить заказ", callback_data="confirm_order")
    keyboard.button(text="⬅ Назад", callback_data="show_cart")
    keyboard.adjust(1)

    await callback.message.edit_text(
        order_text,
        reply_markup=keyboard.as_markup()
    )
    await callback.answer()

# Подтвердить заказ
@dp.callback_query(F.data == "confirm_order")
async def confirm_order(callback: CallbackQuery):
    user_id = callback.from_user.id

    if user_id not in user_carts or not user_carts[user_id]:
        await callback.answer("Корзина пуста!", show_alert=True)
        return

    cart_items = user_carts[user_id]
    total_sum = sum(item.total_price for item in cart_items)

    # Формируем текст заказа
    order_text = "<b>Заказ оформлен!</b> 🎉\n\n"
    order_text += "Ваш заказ:\n"
    for item in cart_items:
        order_text += f"🍕 {item.pizza_name} - {item.quantity} шт. = {item.total_price}₽\n"

    order_text += f"\n<b>Итого: {total_sum}₽</b>\n\n"
    order_text += "Спасибо за заказ! 🍕"

    # Очищаем корзину
    user_carts[user_id] = []

    await callback.message.edit_text(
        order_text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🍕 Меню", callback_data="show_menu")],
            [InlineKeyboardButton(text="🛒 Корзина", callback_data="show_cart")]
        ])
    )
    await callback.answer()

# Назад к главному меню
@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery):
    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="🍕 Меню", callback_data="show_menu")
    keyboard.button(text="🛒 Корзина", callback_data="show_cart")
    keyboard.button(text="📦 Оформить заказ", callback_data="checkout")
    keyboard.adjust(1)

    await callback.message.edit_text(
        "Добро пожаловать в <b>Пиццерию AI</b>! 🍕\n\n"
        "Выберите действие:",
        reply_markup=keyboard.as_markup()
    )
    await callback.answer()

# Обработчик для всех остальных callback
@dp.callback_query()
async def unknown_callback(callback: CallbackQuery):
    await callback.answer("Неизвестная команда!", show_alert=True)

# Запуск бота
if __name__ == "__main__":
    try:
        dp.run_polling(bot)
    except Exception as e:
        logging.error(f"Ошибка запуска бота: {e}")
