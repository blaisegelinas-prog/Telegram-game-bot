import asyncio
import os
import random
import time
from collections import defaultdict
from typing import Dict

import aiohttp
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.types import (
    Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
)
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
HIVIEWS_KEY = os.getenv("HIVIEWS_API_KEY")
MGRAM_KEY = os.getenv("MGRAM_API_KEY")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

balances: Dict[int, float] = defaultdict(float)
last_faucet: Dict[int, float] = defaultdict(float)
ad_index = 0
AD_NETWORKS = ["hiviews", "mgram"]

HOUSE_EDGE = 0.52
FAUCET_COOLDOWN = 3600
FAUCET_AMOUNT = 1.0
MIN_FAUCET_CHANCE = 0.15

async def show_ad(user_id: int, first_name: str, is_start: bool = False):
    global ad_index
    network = AD_NETWORKS[ad_index % len(AD_NETWORKS)]
    ad_index += 1

    if network == "hiviews" and HIVIEWS_KEY:
        url = "https://hiviews.net/api/partner/ad"
        payload = {
            "UserId": user_id,
            "UserFirstName": first_name or "Player",
            "StartPlace": is_start
        }
        headers = {"Authorization": HIVIEWS_KEY, "Content-Type": "application/json"}
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers, timeout=5) as resp:
                    if resp.status == 200:
                        await bot.send_message(user_id, "📢 Ad from HiViews (placeholder)")
        except Exception:
            pass
    elif network == "mgram" and MGRAM_KEY:
        await bot.send_message(user_id, "📢 Ad from MGRAM (placeholder)")
    else:
        await bot.send_message(user_id, "📢 Sponsored message (connect ad networks for real revenue)")

def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧠 Trivia", callback_data="game_trivia")],
        [InlineKeyboardButton(text="🎲 Dice", callback_data="game_dice")],
        [InlineKeyboardButton(text="✊ Rock Paper Scissors", callback_data="game_rps")],
        [InlineKeyboardButton(text="⚡ Reaction Challenge (Unique)", callback_data="game_reaction")],
        [InlineKeyboardButton(text="💰 Claim Faucet", callback_data="faucet")],
        [InlineKeyboardButton(text="💳 Balance", callback_data="balance")],
    ])

@router.message(Command("start"))
async def cmd_start(message: Message):
    await show_ad(message.from_user.id, message.from_user.first_name, is_start=True)
    await message.answer(
        "🎮 Welcome to the Game Bot!\n\n"
        "Play free games. Ads fund the faucet.\n"
        "House edge applies — play for fun.\n\n"
        "Use the buttons below:",
        reply_markup=get_main_keyboard()
    )

@router.callback_query(F.data == "balance")
async def show_balance(callback: CallbackQuery):
    bal = balances[callback.from_user.id]
    await callback.message.answer(f"💳 Your balance: {bal:.2f} Stars")
    await callback.answer()

@router.callback_query(F.data == "faucet")
async def claim_faucet(callback: CallbackQuery):
    uid = callback.from_user.id
    now = time.time()
    if now - last_faucet[uid] < FAUCET_COOLDOWN:
        wait = int(FAUCET_COOLDOWN - (now - last_faucet[uid]))
        await callback.message.answer(f"⏳ Faucet on cooldown. Try again in {wait //