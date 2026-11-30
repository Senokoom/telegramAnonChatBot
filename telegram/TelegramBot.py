from logging import Logger
#f
from aiogram import Bot, Dispatcher, F, Router
import asyncio
import os

from aiogram.filters.command import Command
from aiogram.exceptions import AiogramError
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from dotenv import load_dotenv
from logger import Log
from managers.UserManager import UserManager


class SetupStates(StatesGroup):
    waiting_value = State()

class TelegramBot:

    SETUP_FIELDS = {
        "name": "Имя",
        "age": "Возраст",
        "sex": "Пол",
        "location": "Локация"
    }

    def __init__(self):
        self.log = Log("telegram", "telegram").logger
        self.log.info("---------------------------------------------NEW SESSION----------------------------------------------------")
        load_dotenv()
        token = os.getenv("TELEGRAM_TOKEN")
        try:
            self.router = Router()
            self.bot = Bot(token=token)
            self.dp = Dispatcher(storage=MemoryStorage())
            self.dp.include_router(router=self.router)
            self._register_handlers()
            self.user_manager = UserManager()
            self.log.info("Бот ТГ успешно запущен")
        except AiogramError as e:
            self.log.error(f"Бот обрушился с ошибкой {e}")

    def _register_handlers(self):
        self.log.info("Регестрирую handlers")
        self.router.message.register(self.start_cmd, CommandStart())
        self.router.message.register(self.setup_user_profile, Command('setup'))
        self.router.message.register(self.show_user_info, Command('info'))
        self.router.callback_query.register(self.on_setup_field_selected, F.data)
        self.router.message.register(self.process_setup_value, SetupStates.waiting_value, F.text)
        self.router.message.register(self.echo_text, F.text)




    def _get_setup_keyboard(self) -> InlineKeyboardMarkup:
        buttons = [
            [InlineKeyboardButton(text=label, callback_data=f"setup:{field}")]
            for field, label in self.SETUP_FIELDS.items()
        ]
        return InlineKeyboardMarkup(inline_keyboard=buttons)

    async def on_setup_field_selected(self, callback: CallbackQuery, state: FSMContext):
        field = callback.data.split(":")[1]  # Получаем "name", "age" или "sex"
        await state.update_data(selected_field=field)
        await state.set_state(SetupStates.waiting_value)

        await callback.message.answer(f"Введите новое значение для поля «{self.SETUP_FIELDS[field]}»:")
        await callback.answer()


    async def show_user_info(self, message: Message):
        await self.send_str_message(message.from_user.id, str(self.user_manager.get_user_by_id(message.from_user.id).toDict()))



    async def process_setup_value(self, message: Message, state: FSMContext):
        data = await state.get_data()
        field = data["selected_field"]
        value = message.text.strip()
        user = self.user_manager.get_user_by_id(message.from_user.id)
        user_dict = user.toDict()
        # Простая проверка для числового поля age
        if field == "age":
            if not value.isdigit():
                await message.answer("Возраст должен быть числом. Попробуйте ещё раз:")
                return
            value = int(value)

        user_dict[field] = value

        # Обновляем поле в твоём user_manager (подставь свой метод обновления)

        self.user_manager.update_user(user_dict)

        await message.answer(f"Поле «{self.SETUP_FIELDS[field]}» успешно обновлено!")
        await state.clear()



    async def setup_user_profile(self, message: Message, state: FSMContext):
        await state.clear()
        await message.answer(
            "Выберите, что хотите настроить:",
            reply_markup=self._get_setup_keyboard(),
        )


    async def send_str_message(self, user_id, message_text: str):
        await self.bot.send_message(user_id, text=message_text)


    async def start_cmd(self, message: Message, state: FSMContext):
        """
        Реакция на /start
        """
        self.log.info("Получил команду /start")
        #Из этого состоит message.from_user
        '''
        id=994917029
         is_bot=False
          first_name='Лев'
           last_name='Кочин'
            username='levkoch1n'
             language_code='ru'
              is_premium=None
               added_to_attachment_menu=None
                can_join_groups=None
                 can_read_all_group_messages=None
                  supports_guest_queries=None
                   supports_inline_queries=None
                    can_connect_to_business=None
                     has_main_web_app=None
                      has_topics_enabled=None
                       allows_users_to_create_topics=None
                        can_manage_bots=None
                         supports_join_request_queries=None
        '''
        response = self.user_manager.get_user_by_id(str(message.from_user.id))
        if response:
            self.log.info("User найден в нашей базе")
            await self.send_str_message(message.from_user.id,f"User is found: {response}\nId: {message.from_user.id}")
        else:
            self.log.info("User НЕ найден в нашей базе, сохраняю нового User в память")
            msg_user = message.from_user
            self.user_manager.create_and_save_user({
                "id": str(message.from_user.id),
                "name": f"{msg_user.first_name or ''} {msg_user.last_name or ''}".strip() or msg_user.username or "",
                "age": 0,
                "sex": ''
            })
            await self.setup_user_profile(message, state)

    async def echo_text(self, message):
        await message.answer(message.text)

    async def start_bot(self):
        await self.dp.start_polling(self.bot)