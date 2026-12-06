import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# ВСТАВЬТЕ СЮДА ВАШ ТОКЕН ОТ @BotFather
BOT_TOKEN = "9261287833:AAGhqF4mgDM0ZYNACl4_RSSUtB8MTGao97E"
ADMIN_ID = 8471049849

# Временное хранилище анкет в памяти (для простоты). 
# В реальном проекте лучше использовать базу данных (SQLite, PostgreSQL).
applications = {}

# Настройка логирования
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- Машина состояний (FSM) для пошагового заполнения анкеты ---
class Form(StatesGroup):
    name = State()
    age = State()
    username = State()


# 1. Обработчик команды /start
@dp.message(Command("start"))
async def cmd_start(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="соц сети", callback_data="socials")],
        [InlineKeyboardButton(text="стать тестером", callback_data="become_tester")]
    ])
    await message.answer(
        "привет я Kova Tester, и я ищу себе тестеров для тестинга моего мессенеджера Kova!",
        reply_markup=kb
    )


# 2. Обработчик кнопки "соц сети"
@dp.callback_query(F.data == "socials")
async def cb_socials(call: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Телеграм канал", url="https://t.me/kovalevic4h")],
        [InlineKeyboardButton(text="менеджер", url="https://t.me/kova_chat")]
    ])
    await call.message.edit_text(
        "наши соц сети внизу, выбери кнопку и нажми на нее!",
        reply_markup=kb
    )
    await call.answer()


# 3. Обработчик кнопки "стать тестером"
@dp.callback_query(F.data == "become_tester")
async def cb_become_tester(call: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="я согласен с правилами", callback_data="agree_rules")]
    ])
    text = (
        "правила договоренности с пользователем:\n\n"
        "1. распространение закрытого бета тестирования запрещено\n"
        "2. распространение и слив файлов/видео/фото запрещено\n"
        "и похожее"
    )
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


# 4. Обработчик кнопки "я согласен с правилами" (начало анкеты)
@dp.callback_query(F.data == "agree_rules")
async def cb_agree_rules(call: CallbackQuery, state: FSMContext):
    await call.message.answer("1. ваше имя : \n(Напишите ваше имя)")
    await call.answer()
    await state.set_state(Form.name)


# 5. Пошаговый сбор данных анкеты
@dp.message(Form.name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("2. возраст (14) : \n(Напишите ваш возраст)")
    await state.set_state(Form.age)


@dp.message(Form.age)
async def process_age(message: Message, state: FSMContext):
    await state.update_data(age=message.text)
    await message.answer("3. ваш username : \n(Напишите ваш @username или просто имя пользователя)")
    await state.set_state(Form.username)


@dp.message(Form.username)
async def process_username(message: Message, state: FSMContext, bot: Bot):
    await state.update_data(username=message.text)
    data = await state.get_data()
    
    user_id = message.from_user.id
    user_tag = f"@{message.from_user.username}" if message.from_user.username else f"ID: {user_id}"
    
    # Сохраняем анкету во временное хранилище
    applications[user_id] = data
    
    # Отправляем уведомление администратору
    kb_check = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="проверить", callback_data=f"check_app_{user_id}")]
    ])
    
    await bot.send_message(
        ADMIN_ID,
        f"Пользователь {user_tag} отправил анкету проверим ее?",
        reply_markup=kb_check
    )
    
    await message.answer("Анкета успешно отправлена администратору на проверку!")
    await state.clear() # Завершаем сбор данных


# 6. Админ нажимает "проверить"
@dp.callback_query(F.data.startswith("check_app_"))
async def cb_check_app(call: CallbackQuery, bot: Bot):
    user_id = int(call.data.split("_")[2])
    
    if user_id not in applications:
        await call.answer("Анкета не найдена или уже обработана", show_alert=True)
        return
    
    data = applications[user_id]
    form_text = (
        f"📋 *Анкета пользователя:*\n\n"
        f"1. Имя: {data['name']}\n"
        f"2. Возраст: {data['age']}\n"
        f"3. Username: {data['username']}"
    )
    
    kb_decision = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="одобрить", callback_data=f"approve_{user_id}"),
            InlineKeyboardButton(text="отказ", callback_data=f"reject_{user_id}")
        ]
    ])
    
    # Редактируем сообщение админа, показывая саму анкету и кнопки решения
    await call.message.edit_text(form_text, reply_markup=kb_decision, parse_mode="Markdown")
    await call.answer()


# 7. Админ нажимает "одобрить"
@dp.callback_query(F.data.startswith("approve_"))
async def cb_approve(call: CallbackQuery, bot: Bot):
    user_id = int(call.data.split("_")[1])
    
    try:
        await bot.send_message(user_id, "ваша анкета была одобрена скоро с вами свяжутся!")
        await call.message.edit_text(f"✅ Анкета пользователя {user_id} одобрена.")
        await call.answer("Одобрено")
    except Exception as e:
        await call.answer("Ошибка при отправке уведомления пользователю", show_alert=True)
    
    # Удаляем из временного хранилища
    if user_id in applications:
        del applications[user_id]


# 8. Админ нажимает "отказ"
@dp.callback_query(F.data.startswith("reject_"))
async def cb_reject(call: CallbackQuery, bot: Bot):
    user_id = int(call.data.split("_")[1])
    
    try:
        await bot.send_message(user_id, "ваша анкета была отклонена попробуйте позже:(")
        await call.message.edit_text(f"❌ Анкета пользователя {user_id} отклонена.")
        await call.answer("Отклонено")
    except Exception as e:
        await call.answer("Ошибка при отправке уведомления пользователю", show_alert=True)
    
    # Удаляем из временного хранилища
    if user_id in applications:
        del applications[user_id]


# Запуск бота
async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
