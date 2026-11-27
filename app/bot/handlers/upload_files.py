from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.bot.keyboards.layout import smart_layout
from app.database.session import async_session
from app.services.auth.permissions import get_user_by_telegram_id, is_user_active
from app.services.categories import list_categories
from app.services.files.service import upload_file

router = Router()


class UploadFile(StatesGroup):
    category = State()
    waiting_file = State()


def _markup(rows):
    return InlineKeyboardMarkup(inline_keyboard=smart_layout(rows))


@router.callback_query(F.data == "upload:file")
async def upload_file_start(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    async with async_session() as session:
        user = await get_user_by_telegram_id(session, callback.from_user.id)
        if not await is_user_active(user) or user.role.value not in ("SUPERADMIN", "COACH"):
            await callback.answer("Нет доступа", show_alert=True)
            return
        categories = [
            c
            for c in await list_categories(session, include_archived=False)
            if c.parent_id is None
        ]
        children = []
        for root in list(categories):
            children.extend(await list_categories(session, root.id))
        all_cats = categories + children
    rows = [
        [InlineKeyboardButton(text=f"📂 {c.name}", callback_data=f"upload:cat:{c.code}")]
        for c in all_cats
    ]
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main")])
    await callback.message.edit_text(
        "📎 Выберите раздел для загрузки файла:", reply_markup=_markup(rows)
    )


@router.callback_query(F.data.startswith("upload:cat:"))
async def upload_file_category(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    code = (callback.data or "").removeprefix("upload:cat:")
    async with async_session() as session:
        user = await get_user_by_telegram_id(session, callback.from_user.id)
        if not await is_user_active(user) or user.role.value not in ("SUPERADMIN", "COACH"):
            await callback.answer("Нет доступа", show_alert=True)
            return
        from app.services.categories import get_category

        category = await get_category(session, code)
        if category is None:
            await callback.answer("Раздел не найден", show_alert=True)
            return
    await state.update_data(upload_category=code)
    await state.set_state(UploadFile.waiting_file)
    await callback.message.edit_text(
        f"📎 Отправьте файл для раздела <b>{category.name}</b>.\n"
        "Поддерживаются любые типы файлов. Для отмены — /cancel.",
        parse_mode="HTML",
    )


@router.message(
    UploadFile.waiting_file,
    F.content_type.in_(
        ["document", "photo", "video", "audio", "voice", "animation", "video_note"]
    ),
)
async def upload_file_receive(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    category_code = data.get("upload_category")
    if not category_code:
        await message.answer("Состояние устарело. Начните заново.")
        await state.clear()
        return

    telegram_file = None
    filename = "file"
    content_type = "application/octet-stream"
    if message.document:
        telegram_file = message.document
        filename = message.document.file_name or "file"
        content_type = message.document.mime_type or "application/octet-stream"
    elif message.photo:
        telegram_file = message.photo[-1]
        filename = "photo.jpg"
        content_type = "image/jpeg"
    elif message.video:
        telegram_file = message.video
        filename = message.video.file_name or "video.mp4"
        content_type = message.video.mime_type or "video/mp4"
    elif message.audio:
        telegram_file = message.audio
        filename = message.audio.file_name or "audio.mp3"
        content_type = message.audio.mime_type or "audio/mpeg"
    elif message.voice:
        telegram_file = message.voice
        filename = "voice.ogg"
        content_type = "audio/ogg"
    elif message.animation:
        telegram_file = message.animation
        filename = message.animation.file_name or "animation.gif"
        content_type = message.animation.mime_type or "video/mp4"
    elif message.video_note:
        telegram_file = message.video_note
        filename = "video_note.mp4"
        content_type = "video/mp4"

    if telegram_file is None:
        await message.answer("Не удалось определить файл.")
        return

    try:
        tf = await message.bot.get_file(telegram_file.file_id)
        payload = await message.bot.download_file(tf.file_path)
        if hasattr(payload, "read"):
            payload = payload.read()
        payload = payload if isinstance(payload, bytes) else bytes(payload)

        async with async_session() as session:
            user = await get_user_by_telegram_id(session, message.from_user.id)
            if not await is_user_active(user) or user.role.value not in ("SUPERADMIN", "COACH"):
                await message.answer("Нет доступа.")
                return
            record = await upload_file(
                session,
                category_code=category_code,
                title=filename,
                description=None,
                file_bytes=payload,
                filename=filename,
                content_type=content_type,
                created_by_id=user.id,
            )
        await message.answer(
            f"✅ Файл «{filename}» добавлен в раздел. Запись: <b>{record.title}</b>",
            parse_mode="HTML",
        )
    except Exception as exc:  # noqa: BLE001
        await message.answer(f"❌ Не удалось загрузить файл: {exc}")
    finally:
        await state.clear()
