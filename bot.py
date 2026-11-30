import asyncio
import logging
import os
import random
import time
from collections import defaultdict

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

router = Router()
dp = Dispatcher()
dp.include_router(router)

# These are in-memory demo points, not Telegram Stars or redeemable currency.
balances: dict[int, int] = defaultdict(int)
last_faucet: dict[int, float] = {}
pending_trivia: dict[int, int] = {}
reaction_started: dict[int, float] = {}

TRIVIA = [
    ("Which planet is known as the Red Planet?", ["Venus", "Mars", "Jupiter"], 1),
    ("How many sides does a hexagon have?", ["Five", "Six", "Eight"], 1),
    ("What is the largest ocean on Earth?", ["Atlantic", "Pacific", "Indian"], 1),
    ("Which animal is the tallest?", ["Elephant", "Giraffe", "Ostrich"], 1),
]


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Trivia", callback_data="game:trivia")],
        [InlineKeyboardButton(text="🎲 Dice", callback_data="game:dice")],
        [InlineKeyboardButton(text="✊ Rock Paper Scissors", callback_data="game:rps")],
        [InlineKeyboardButton(text="⚡ Reaction challenge", callback_data="game:reaction")],
        [InlineKeyboardButton(text="💰 Claim free points", callback_data="game:faucet")],
        [InlineKeyboardButton(text="💳 Points balance", callback_data="game:balance")],
    ])


def rps_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🪨 Rock", callback_data="rps:rock"),
         InlineKeyboardButton(text="📄 Paper", callback_data="rps:paper"),
         InlineKeyboardButton(text="✂️ Scissors", callback_data="rps:scissors")],
    ])


@router.message(Command("start"))
async def start(message: Message) -> None:
    logger.info("Received /start from Telegram user %s", message.from_user.id if message.from_user else "unknown")
    await message.answer(
        "🎮 Welcome! Choose a free mini-game below.\n\n"
        "Points are for fun only: they are not Telegram Stars, have no cash value, "
        "and cannot be purchased or withdrawn.",
        reply_markup=main_keyboard(),
    )


@router.message(Command("help"))
async def help_command(message: Message) -> None:
    await message.answer("Use /start to open the game menu. Use /balance to check your demo points.")


@router.message(Command("balance"))
async def balance_command(message: Message) -> None:
    user_id = message.from_user.id
    await message.answer(f"💳 Your demo balance: {balances[user_id]} points (no cash value).")


@router.callback_query(F.data == "game:balance")
async def show_balance(callback: CallbackQuery) -> None:
    await callback.answer(f"Your demo balance: {balances[callback.from_user.id]} points", show_alert=True)


@router.callback_query(F.data == "game:faucet")
async def claim_points(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    now = time.time()
    cooldown = 60 * 60
    previous = last_faucet.get(user_id, 0)
    if now - previous < cooldown:
        remaining = int(cooldown - (now - previous))
        await callback.answer(f"Try again in {remaining // 60}m {remaining % 60}s.", show_alert=True)
        return
    last_faucet[user_id] = now
    balances[user_id] += 1
    await callback.answer("You claimed 1 free demo point!", show_alert=True)


@router.callback_query(F.data == "game:trivia")
async def start_trivia(callback: CallbackQuery) -> None:
    question, choices, answer_index = random.choice(TRIVIA)
    user_id = callback.from_user.id
    pending_trivia[user_id] = answer_index
    buttons = [[InlineKeyboardButton(text=choice, callback_data=f"trivia:{index}")]
               for index, choice in enumerate(choices)]
    await callback.message.answer(question, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()


@router.callback_query(F.data.startswith("trivia:"))
async def answer_trivia(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    expected = pending_trivia.pop(user_id, None)
    if expected is None:
        await callback.answer("Start a new trivia question from the menu.", show_alert=True)
        return
    selected = int(callback.data.split(":", 1)[1])
    if selected == expected:
        balances[user_id] += 1
        await callback.answer("Correct! +1 demo point.", show_alert=True)
    else:
        await callback.answer("Not quite—try another question!", show_alert=True)


@router.callback_query(F.data == "game:dice")
async def play_dice(callback: CallbackQuery, bot: Bot) -> None:
    dice_message = await bot.send_dice(chat_id=callback.message.chat.id, emoji="🎲")
    if dice_message.dice and dice_message.dice.value >= 5:
        balances[callback.from_user.id] += 1
        await callback.message.answer("🎉 You rolled 5 or 6: +1 demo point!")
    else:
        await callback.message.answer("Roll a 5 or 6 next time to earn 1 demo point.")
    await callback.answer()


@router.callback_query(F.data == "game:rps")
async def start_rps(callback: CallbackQuery) -> None:
    await callback.message.answer("Choose your move:", reply_markup=rps_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("rps:"))
async def play_rps(callback: CallbackQuery) -> None:
    user_choice = callback.data.split(":", 1)[1]
    bot_choice = random.choice(("rock", "paper", "scissors"))
    if user_choice == bot_choice:
        result = "It's a tie!"
    elif (user_choice, bot_choice) in {
        ("rock", "scissors"), ("paper", "rock"), ("scissors", "paper")
    }:
        balances[callback.from_user.id] += 1
        result = "You win! +1 demo point."
    else:
        result = "I win this round—try again!"
    await callback.message.answer(f"You chose {user_choice}; I chose {bot_choice}. {result}")
    await callback.answer()


@router.callback_query(F.data == "game:reaction")
async def start_reaction(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    reaction_started.pop(user_id, None)
    await callback.message.answer("Get ready… the button will appear shortly.")
    await callback.answer()
    await asyncio.sleep(random.uniform(2, 5))
    reaction_started[user_id] = time.monotonic()
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚡ TAP NOW!", callback_data="reaction:tap")]
    ])
    await callback.message.answer("⚡ TAP!", reply_markup=keyboard)


@router.callback_query(F.data == "reaction:tap")
async def reaction_tap(callback: CallbackQuery) -> None:
    started = reaction_started.pop(callback.from_user.id, None)
    if started is None:
        await callback.answer("That round is over. Start another from the menu.", show_alert=True)
        return
    elapsed = time.monotonic() - started
    balances[callback.from_user.id] += 1
    await callback.answer(f"Nice reflexes: {elapsed:.2f}s! +1 demo point.", show_alert=True)


@router.callback_query()
async def unknown_callback(callback: CallbackQuery) -> None:
    await callback.answer("That button is no longer available. Send /start for the menu.")


async def main() -> None:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is missing. Set it in the environment or a local .env file.")

    bot = Bot(token=token)
    try:
        # getUpdates cannot run while a webhook is configured. Clear any old webhook
        # without dropping queued updates before starting long polling.
        await bot.delete_webhook(drop_pending_updates=False)
        identity = await bot.get_me()
        logger.info("Starting polling for @%s (id=%s)", identity.username, identity.id)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception:
        logger.exception("Telegram bot polling stopped due to an error")
        raise
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped")
