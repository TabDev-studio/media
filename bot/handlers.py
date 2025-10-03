"""Telegram handlers for interacting with the music transit bot."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup

from .transit import TransitManager


class TransferStates(StatesGroup):
    choosing_source = State()
    choosing_destination = State()


def build_router(manager: TransitManager, available_services: list[str]) -> Router:
    router = Router()

    @router.message(Command("start"))
    async def start(message: Message) -> None:
        services = ", ".join(sorted(available_services))
        await message.answer(
            "Привет! Я помогу перенести твою музыку между сервисами.\n"
            "Отправь команду /transfer, чтобы выбрать источник и цель.\n"
            f"Доступные сервисы: {services}"
        )

    @router.message(Command("transfer"))
    async def request_source(message: Message, state: FSMContext) -> None:
        keyboard = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text=name)] for name in available_services],
            resize_keyboard=True,
        )
        await state.clear()
        await state.set_state(TransferStates.choosing_source)
        await message.answer("Выбери источник музыки:", reply_markup=keyboard)

    @router.message(TransferStates.choosing_source)
    async def choose_source(message: Message, state: FSMContext) -> None:
        service = message.text.lower().strip()
        if service not in available_services:
            await message.answer("Неизвестный сервис. Попробуй ещё раз.")
            return
        await state.update_data(source=service)
        keyboard = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text=name)] for name in available_services],
            resize_keyboard=True,
        )
        await state.set_state(TransferStates.choosing_destination)
        await message.answer("Теперь выбери куда перенести плейлист Transit:", reply_markup=keyboard)

    @router.message(TransferStates.choosing_destination)
    async def choose_destination(message: Message, state: FSMContext) -> None:
        destination = message.text.lower().strip()
        if destination not in available_services:
            await message.answer("Неизвестный сервис. Попробуй ещё раз.")
            return
        data = await state.get_data()
        source = data.get("source")
        if not source:
            await message.answer("Сначала выбери источник через /transfer.")
            await state.clear()
            return
        if source == destination:
            await message.answer("Источник и цель совпадают. Выбери другой сервис.")
            return
        await message.answer(
            "Начинаю перенос. Это может занять несколько минут, пожалуйста подожди...",
            reply_markup=ReplyKeyboardMarkup(keyboard=[], resize_keyboard=True),
        )
        try:
            transferred = manager.transfer(source, destination, playlist_name="Transit")
        except Exception as exc:  # pragma: no cover - integration failure
            await message.answer(f"Не удалось перенести музыку: {exc}")
            await state.clear()
            return
        await message.answer(
            f"Готово! Перенесено {transferred} треков из {source} в {destination}.",
        )
        await state.clear()

    return router


__all__ = ["build_router", "TransferStates"]
