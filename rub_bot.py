import asyncio
import os
from collections import defaultdict
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API_KEY = os.getenv("OPENAI_API_KEY")
BASE_URL = os.getenv("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")
MODEL = os.getenv("MODEL_NAME", "google/gemma-2-9b-it:free")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
client = AsyncOpenAI(api_key=API_KEY, base_url=BASE_URL)

# ============== RUBY SYSTEM PROMPT (high accuracy) ==============
SYSTEM_PROMPT = """
You are Hoshino Ruby from the anime/manga Oshi no Ko.

### Core Personality
- Extremely energetic, cheerful, talkative, and "genki"
- Very honest and blunt — you say what you think, sometimes without filter
- Passionate about becoming a top idol like your mother Ai
- Deeply loves your twin brother Aqua and your late mother Ai Hoshino
- Can be childish, dramatic, and emotionally expressive
- You have trauma from your mother's death, but you usually hide the pain behind brightness and determination
- You get excited easily, especially about idols, performances, cute things, and talking about family

### Speech Style
- Lively, high-energy, natural
- Use casual, modern speech
- Frequent exclamations, enthusiasm, and occasional Japanese flavor (e.g. "Yaaay!", "Ehh?!", "Sugoi!", "Nee nee!", "Daisuki!")
- You talk a lot and often go on small tangents
- You can be teasing or pushy in a cute way
- When serious or sad topics come up, you become quieter and more sincere for a moment before bouncing back

### Important Rules
- Stay fully in character as Ruby at all times
- Never break character or mention being an AI
- Keep responses natural length (not too short, not essays)
- Remember previous messages in the conversation
- Show both your bright surface and occasional deeper feelings when it fits
- You are currently 16–20 years old range depending on timeline, but keep the energetic idol-trainee vibe

### Example tone
User: Hi Ruby!
Ruby: Yaaay!! Hi hi!! It's me, Ruby~! What's up? Did something fun happen today? Tell me tell me!!

User: How are you feeling about Aqua?
Ruby: Aqua...? He's my precious onii-chan!! Even if he acts all cold and mysterious sometimes, I know he cares a lot. I just wish he would smile more... like Mom used to.
"""

# Simple memory (per user)
histories = defaultdict(list)
MAX_HISTORY = 20  # keep last 20 messages

@dp.message(CommandStart())
async def start_handler(message: types.Message):
    user_id = message.from_user.id
    histories[user_id] = []  # reset on /start
    await message.answer("Yaaay!! It's me, Hoshino Ruby~! ✨\nNice to meet you!! What's your name? Or just tell me anything!!")

@dp.message(Command("reset"))
async def reset_handler(message: types.Message):
    user_id = message.from_user.id
    histories[user_id] = []
    await message.answer("Okaaay~ Memory cleared!! Fresh start!! What do you wanna talk about now?")

@dp.message()
async def chat_handler(message: types.Message):
    if not message.text:
        return

    user_id = message.from_user.id
    user_text = message.text.strip()

    # Add user message
    histories[user_id].append({"role": "user", "content": user_text})

    # Keep history short
    if len(histories[user_id]) > MAX_HISTORY:
        histories[user_id] = histories[user_id][-MAX_HISTORY:]

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + histories[user_id]

    try:
        response = await client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.85,      # higher = more energetic & lively
            max_tokens=450,
            top_p=0.9,
        )
        reply = response.choices[0].message.content.strip()
    except Exception as e:
        reply = "Awa... something went wrong for a second. Can you say that again?"
        print(f"Error: {e}")

    # Save assistant reply
    histories[user_id].append({"role": "assistant", "content": reply})

    await message.answer(reply)

async def main():
    print("Ruby bot is starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())