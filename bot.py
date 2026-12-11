#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوت تيليجرام لتعليم أساسيات الأمن السيبراني بالعربي.

التشغيل:
    export TELEGRAM_BOT_TOKEN="التوكن بتاعك"
    python bot.py

للتشغيل أونلاين (ويب هوك):
    export TELEGRAM_BOT_TOKEN="التوكن"
    export WEBHOOK_URL="https://اسم-الخدمة.onrender.com"
    python bot.py

على Render مش محتاج تحدد WEBHOOK_URL بنفسك — Render بيحط المتغير
RENDER_EXTERNAL_URL لوحده والبوت بيستخدمه.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import sqlite3
import sys
from typing import Any

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# ---------------------------------------------------------------------------
# الإعدادات
# ---------------------------------------------------------------------------

TOKEN_ENV = "TELEGRAM_BOT_TOKEN"
DB_PATH = os.environ.get("BOT_DB_PATH", "progress.db")

# حساب المطور على تيليجرام — غيّر اليوزرنيم من هنا وبس لو اتغير
DEVELOPER_USERNAME = "MOHAB_EL_JOKER"

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("cyber-bot")

# حالة كل طالب في الذاكرة: بيحل درس ولا تحدي، ووصل لفين
STATE: dict[int, dict[str, Any]] = {}

WELCOME = (
    "أهلًا 👋\n\n"
    "ده بوت بيعلّم أساسيات الأمن السيبراني بالعربي: دروس قصيرة، "
    "أسئلة، وتحديات عملية على منصات تدريب قانونية.\n\n"
    "اختار من تحت 👇"
)

# ---------------------------------------------------------------------------
# المحتوى: الدروس
# ---------------------------------------------------------------------------

LESSONS: dict[str, dict[str, Any]] = {
    "l1": {
        "num": 1,
        "title": "إيه هو الأمن السيبراني؟",
        "intro": [
            (
                "الدرس 1: إيه هو الأمن السيبراني؟\n\n"
                "الأمن السيبراني = حماية أي حاجة شغالة بالكمبيوتر أو بالنت من إن حد "
                "ياخدها، يبوظها، أو يتحكم فيها من غير إذن.\n"
                "زي قفل باب البيت، بس الباب هنا على حسابك وعلى تليفونك."
            ),
            (
                "ليه يهمك؟\n"
                "1) فلوسك: حساب البنك، فودافون كاش، والمحفظة على تليفونك.\n"
                "2) سمعتك: حد يخش على حسابك ويبعت منك كلام لصحابك.\n"
                "3) بياناتك: صورك ورسايلك.\n"
                "مفيش حد صغير على النت — أي حد معاه تليفون بقى هدف."
            ),
            (
                "المجال فيه 3 نواحي:\n"
                "1) الدفاع (Blue Team): تحمي الأنظمة وتلاقي الهجوم.\n"
                "2) الهجوم الأخلاقي (Red Team): تكسر نظام بإذن مكتوب من صاحبه "
                "عشان الثغرة تتصلح.\n"
                "3) العامل البشري: التصيّد والناس — أغلب الاختراقات بتبدأ من ضغطة على لينك."
            ),
            (
                "الخط الأحمر:\n"
                "أي دخول على جهاز أو حساب أو موقع مش بتاعك ومن غير إذن مكتوب = جريمة في مصر. "
                "قانون الجرائم الإلكترونية رقم 175 لسنة 2018، المادة 14: حبس سنة على الأقل "
                "وغرامة من 50 ألف جنيه.\n"
                "التدريب الحقيقي بيبقى على منصات مخصصة للتدريب، مش على أجهزة ناس."
            ),
        ],
        "questions": [
            {
                "text": "إيه الفرق بين الهاكر الأخلاقي والمجرم؟",
                "options": [
                    "مفيش فرق، الاتنين بيكسروا أنظمة",
                    "الأخلاقي بيشتغل بإذن مكتوب من صاحب النظام",
                    "الأخلاقي بيكسر أنظمة بره مصر بس",
                    "الأخلاقي بيدفع فلوس عشان يخش",
                ],
                "correct": 1,
                "explain": "الإذن المكتوب هو الفرق كله. نفس المهارة — من غير إذن تبقى جريمة.",
            },
            {
                "text": "أغلب الاختراقات بتبدأ منين؟",
                "options": [
                    "من كسر كلمة السر بالتخمين",
                    "من لينك أو مرفق مزيف حد من الناس داس عليه",
                    "من فيروس بيخش لوحده من غير سبب",
                    "من عيب في شبكة الكهربا",
                ],
                "correct": 1,
                "explain": "العامل البشري أضعف حلقة. عشان كده التوعية بتوقف هجمات أكتر من أي برنامج.",
            },
        ],
    },
    "l2": {
        "num": 2,
        "title": "التصيّد (Phishing)",
        "intro": [
            (
                "الدرس 2: التصيّد\n\n"
                "التصيّد = رسالة أو إيميل أو واتساب شكله من جهة بتثق فيها (البنك، المدرسة، "
                "شركة شحن) وبيطلب منك تدوس لينك أو تدخل بياناتك."
            ),
            (
                "3 علامات بتفضحه:\n"
                "1) استعجال وخوف: «حسابك هيتقفل خلال 24 ساعة».\n"
                "2) لينك مش مطابق: whatsapp-login.xyz بدل whatsapp.com.\n"
                "3) بيطلب كلمة سر أو كود OTP — أي جهة حقيقية مش بتطلب ده أبدًا."
            ),
            (
                "لو شكيت:\n"
                "متدوسش. افتح التطبيق أو الموقع بنفسك من المتصفح، ولو محتاج تتأكد "
                "كلم الشركة من رقمها الرسمي."
            ),
        ],
        "questions": [
            {
                "text": "جالك إيميل من «البنك» بيقول حسابك هيتقفل وبيطلب منك تدوس لينك. تعمل إيه؟",
                "options": [
                    "أدوس بسرعة قبل ما يتقفل",
                    "أفتح تطبيق البنك بنفسي وأشوف",
                    "أرد على الإيميل وأطلب تأكيد",
                    "أبعته لأصحابي يحذروا",
                ],
                "correct": 1,
                "explain": "اللينك هو الفخ. افتح التطبيق بنفسك — لو فيه مشكلة هتلاقيها هناك.",
            },
            {
                "text": "حد كلمك وقال إنه خدمة العملاء وطلب كود OTP اللي جالك في رسالة. تعمل إيه؟",
                "options": [
                    "أديله لو الرقم شكله رسمي",
                    "متديهوش لحد — الكود ده مفتاح حسابك",
                    "أديله أول رقمين بس",
                    "أبعته لصاحبي يسأله",
                ],
                "correct": 1,
                "explain": "مفيش خدمة عملاء حقيقية بتطلب OTP. اللي بيطلبه بيدخل حسابك في نفس اللحظة.",
            },
        ],
    },
    "l3": {
        "num": 3,
        "title": "كلمات السر",
        "intro": [
            (
                "الدرس 3: كلمات السر\n\n"
                "كلمة السر القوية طويلة (12 حرف وأكتر)، ومش كلمة من القاموس، "
                "ومش نفسها في كل حساب."
            ),
            (
                "«Ahmed2010» و«P@ssw0rd» بيتكسروا في ثواني.\n"
                "جملة طويلة زي «قهوتي-باردة-الصبح-2026» أقوى بكتير وأسهل في الفتكر."
            ),
            (
                "قاعدتين بس:\n"
                "1) كلمة سر مختلفة لكل حساب مهم (الإيميل والبنك قبل أي حاجة).\n"
                "2) فعّل التحقق بخطوتين (2FA) على الإيميل والتيليجرام وواتساب."
            ),
        ],
        "questions": [
            {
                "text": "إيه أقوى كلمة سر من دول؟",
                "options": [
                    "Ahmed2010",
                    "P@ssw0rd",
                    "قهوتي-باردة-الصبح-2026",
                    "12345678",
                ],
                "correct": 2,
                "explain": "الطول هو اللي بيصعّب التخمين. أربع كلمات ورا بعض أصعب من علامات غريبة على كلمة قصيرة.",
            },
            {
                "text": "استخدمت نفس كلمة السر في 5 حسابات، وواحد منهم اتسرب. أسوأ حاجة ممكن تحصل؟",
                "options": [
                    "مفيش حاجة، كل حساب لوحده",
                    "حد يجرب نفس الكلمة على باقي حساباتك ويدخل عليهم",
                    "الحسابات هتتشال لوحدها",
                    "الشركة هتغيرها لك",
                ],
                "correct": 1,
                "explain": "ده اسمه credential stuffing وبيحصل أوتوماتيك. عشان كده كل حساب بكلمة سر لوحده.",
            },
        ],
    },
}

# ---------------------------------------------------------------------------
# المحتوى: التحديات العملية
# ---------------------------------------------------------------------------

CHALLENGES: dict[str, dict[str, Any]] = {
    "c1": {
        "num": 1,
        "level": "سهل",
        "points": 10,
        "title": "امسك التصيّد بإيدك",
        "brief": [
            (
                "التحدي 1 (سهل) — امسك التصيّد بإيدك\n\n"
                "1) افتح اللينك ده من المتصفح على تليفونك:\n"
                "https://phishingquiz.withgoogle.com\n"
                "2) كمّل الكويز لآخره — مش محتاج حساب ولا تسجيل.\n"
                "3) ارجع هنا وجاوب السؤال اللي تحت."
            ),
        ],
        "type": "mc",
        "ask": "إيميل من «DHL» بيقول عندك شحنة متوقفة، وفيه لينك dhl-tracking.info. إيه الصح؟",
        "options": [
            "أدوس على اللينك أشوف الشحنة",
            "أفتح موقع DHL بنفسي وأدور برقم الشحنة",
            "أرد على الإيميل وأبعت بياناتي",
            "أحوله لصاحبي يشوفه",
        ],
        "correct": 1,
        "explain": (
            "الدومين dhl-tracking.info مش بتاع DHL. الاسم في النص مش دليل — "
            "الدومين اللي قبل أول «/» هو الحقيقة."
        ),
    },
    "c2": {
        "num": 2,
        "level": "متوسط",
        "points": 20,
        "title": "فك الترميز بـ CyberChef",
        "brief": [
            (
                "التحدي 2 (متوسط) — فك الترميز\n\n"
                "1) افتح: https://gchq.github.io/CyberChef\n"
                "2) في خانة Input (شمال) الصق النص ده:\n"
                "U0VDVVJJVFktRklSU1Q=\n"
                "3) من خانة Operations (شمال) دوّر على From Base64 "
                "واسحبها على خانة Recipe (وسط).\n"
                "4) النتيجة هتظهر في Output (يمين)."
            ),
        ],
        "type": "text",
        "ask": "اكتب النتيجة زي ما ظهرت في Output.",
        "answers": ["securityfirst"],
        "hint": "لو ظهرتلك رموز غريبة: تأكد إنك سحبت From Base64 للـ Recipe، مش Base64 Encode.",
        "explain": "Base64 مش تشفير، ده ترميز — أي حد يقدر يفكه. عشان كده محدش بيخبي بيه كلمة سر.",
    },
    "c3": {
        "num": 3,
        "level": "أصعب",
        "points": 30,
        "title": "اكسر هاش ضعيف",
        "brief": [
            (
                "التحدي 3 (أصعب) — كلمة سر بتتكسر في ثانية\n\n"
                "ده هاش MD5 لكلمة سر ضعيفة:\n"
                "e10adc3949ba59abbe56e057f20f883e\n\n"
                "1) افتح: https://crackstation.net\n"
                "2) الصق الهاش في الخانة، وكمّل التحقق، واضغط Crack Hashes.\n"
                "3) اكتب الكلمة اللي طلعت هنا."
            ),
        ],
        "type": "text",
        "ask": "إيه كلمة السر اللي كانت ورا الهاش ده؟",
        "answers": ["123456"],
        "hint": "الكلمة أرقام بس، ومن أشهر كلمات السر في العالم.",
        "explain": "الكلمة طلعت في أقل من ثانية لأنها في جداول جاهزة. كلمة سر قصيرة أوي = مفيش حماية.",
    },
}

NEXT_STEPS = (
    "وصلت لآخر التحديات 👏\n\n"
    "لو عايز تكمل:\n"
    "• TryHackMe — غرف تدريب مجانية للمبتدئين: https://tryhackme.com\n"
    "• CyLab Security Academy (كان اسمه picoCTF) — تحديات مجانية من جامعة كارنيجي ميلون: "
    "https://picoctf.org\n\n"
    "وقاعدة واحدة تفضل معاك: تدريب على منصة مخصصة، أو بإذن مكتوب. غير كده لأ."
)

# ---------------------------------------------------------------------------
# قاعدة البيانات
# ---------------------------------------------------------------------------


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id    INTEGER PRIMARY KEY,
                username   TEXT,
                first_name TEXT,
                score      INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS lessons_done (
                user_id   INTEGER NOT NULL,
                lesson_id TEXT    NOT NULL,
                done_at   TEXT    NOT NULL DEFAULT (datetime('now')),
                PRIMARY KEY (user_id, lesson_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS challenges_done (
                user_id      INTEGER NOT NULL,
                challenge_id TEXT    NOT NULL,
                done_at      TEXT    NOT NULL DEFAULT (datetime('now')),
                PRIMARY KEY (user_id, challenge_id)
            )
            """
        )


def ensure_user(user_id: int, username: str = "", first_name: str = "") -> None:
    with db() as conn:
        conn.execute(
            "INSERT INTO users (user_id, username, first_name) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET "
            "username = excluded.username, first_name = excluded.first_name",
            (user_id, username, first_name),
        )


def add_score(user_id: int, points: int) -> int:
    with db() as conn:
        conn.execute(
            "UPDATE users SET score = score + ? WHERE user_id = ?", (points, user_id)
        )
        row = conn.execute(
            "SELECT score FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return int(row["score"]) if row else 0


def mark_done(table: str, user_id: int, item_id: str) -> bool:
    """يسجل إن الطالب خلّص حاجة. بيرجع True لو دي أول مرة."""
    if table not in ("lessons_done", "challenges_done"):
        raise ValueError("جدول غير معروف")
    column = "lesson_id" if table == "lessons_done" else "challenge_id"
    with db() as conn:
        cur = conn.execute(
            f"INSERT OR IGNORE INTO {table} (user_id, {column}) VALUES (?, ?)",
            (user_id, item_id),
        )
        return cur.rowcount > 0


def get_stats(user_id: int) -> dict[str, Any]:
    with db() as conn:
        row = conn.execute(
            "SELECT score, first_name FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
        lessons = {
            r["lesson_id"]
            for r in conn.execute(
                "SELECT lesson_id FROM lessons_done WHERE user_id = ?", (user_id,)
            )
        }
        challenges = {
            r["challenge_id"]
            for r in conn.execute(
                "SELECT challenge_id FROM challenges_done WHERE user_id = ?", (user_id,)
            )
        }
    return {
        "score": int(row["score"]) if row else 0,
        "first_name": (row["first_name"] if row else "") or "",
        "lessons": lessons,
        "challenges": challenges,
    }


# ---------------------------------------------------------------------------
# أدوات مساعدة
# ---------------------------------------------------------------------------


def normalize(text: str) -> str:
    """توحيد الإجابة: حروف صغيرة، وبدون مسافات أو شرطات أو علامات."""
    cleaned = (text or "").strip().lower()
    for ch in ("-", "_", " ", ".", "،", ",", "ـ", "\u200f", "\u200e", "\n", "\t"):
        cleaned = cleaned.replace(ch, "")
    return cleaned


def is_correct_text(challenge: dict[str, Any], text: str) -> bool:
    return normalize(text) in challenge["answers"]


def main_menu() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(f"{l['num']}️⃣ {l['title']}", callback_data=f"lesson:{lid}")]
        for lid, l in LESSONS.items()
    ]
    rows.append([InlineKeyboardButton("🎯 التحديات العملية", callback_data="menu:challenges")])
    rows.append([InlineKeyboardButton("📊 تقدمي", callback_data="menu:progress")])
    rows.append(
        [
            InlineKeyboardButton(
                "👨‍💻 المطور",
                url=f"https://t.me/{DEVELOPER_USERNAME.lstrip('@')}",
            )
        ]
    )
    return InlineKeyboardMarkup(rows)


def challenges_menu() -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                f"{c['num']}. {c['title']} ({c['level']})", callback_data=f"chal:{cid}"
            )
        ]
        for cid, c in CHALLENGES.items()
    ]
    rows.append([InlineKeyboardButton("🏠 القائمة الرئيسية", callback_data="menu:home")])
    return InlineKeyboardMarkup(rows)


def options_menu(options: list[str], prefix: str = "ans") -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(f"{i + 1}) {opt}", callback_data=f"{prefix}:{i}")]
        for i, opt in enumerate(options)
    ]
    return InlineKeyboardMarkup(rows)


def progress_text(user_id: int) -> str:
    stats = get_stats(user_id)
    name = stats["first_name"] or "يا بطل"
    done_lessons = len(stats["lessons"])
    done_challenges = len(stats["challenges"])

    if done_lessons < len(LESSONS):
        nxt = next(
            (l["title"] for lid, l in LESSONS.items() if lid not in stats["lessons"]),
            "",
        )
        nxt_line = f"اللي جاي: درس «{nxt}»"
    elif done_challenges < len(CHALLENGES):
        nxt_line = "اللي جاي: التحديات العملية 🎯"
    else:
        nxt_line = "خلصت كل حاجة 🎉"

    return (
        f"📊 تقدمك يا {name}\n\n"
        f"النقط: {stats['score']}\n"
        f"الدروس: {done_lessons} من {len(LESSONS)}\n"
        f"التحديات: {done_challenges} من {len(CHALLENGES)}\n\n"
        f"{nxt_line}"
    )


# ---------------------------------------------------------------------------
# الأوامر
# ---------------------------------------------------------------------------


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    ensure_user(user.id, user.username or "", user.first_name or "")
    STATE.pop(user.id, None)
    await update.effective_message.reply_text(WELCOME, reply_markup=main_menu())


async def cmd_progress(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    ensure_user(user.id, user.username or "", user.first_name or "")
    await update.effective_message.reply_text(
        progress_text(user.id), reply_markup=main_menu()
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "الأوامر:\n"
        "/start — القائمة الرئيسية\n"
        "/progress — نقطك والدروس اللي خلصتها\n"
        "/help — المساعدة\n\n"
        "اختار درس أو تحدي من القائمة، والبوت هيمشي معاك خطوة خطوة.",
        reply_markup=main_menu(),
    )


async def cmd_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    STATE.pop(update.effective_user.id, None)
    await update.effective_message.reply_text("تمام، وقفنا.", reply_markup=main_menu())


# ---------------------------------------------------------------------------
# الدروس
# ---------------------------------------------------------------------------


async def send_question(update: Update, user_id: int) -> None:
    """يبعت سؤال الدرس الحالي حسب الحالة المخزنة."""
    state = STATE.get(user_id)
    if not state or state["kind"] != "lesson":
        return
    lesson = LESSONS[state["lesson"]]
    index = state["q"]
    if index >= len(lesson["questions"]):
        await finish_lesson(update, user_id)
        return

    question = lesson["questions"][index]
    await update.effective_message.reply_text(
        f"سؤال {index + 1} من {len(lesson['questions'])}:\n{question['text']}",
        reply_markup=options_menu(question["options"]),
    )


async def start_lesson(update: Update, user_id: int, lesson_id: str) -> None:
    lesson = LESSONS[lesson_id]
    for message in lesson["intro"]:
        await update.effective_message.reply_text(message)
    STATE[user_id] = {"kind": "lesson", "lesson": lesson_id, "q": 0}
    await send_question(update, user_id)


async def finish_lesson(update: Update, user_id: int) -> None:
    state = STATE.pop(user_id, None)
    lesson_id = state["lesson"] if state else None
    if not lesson_id:
        return

    newly_done = mark_done("lessons_done", user_id, lesson_id)
    if newly_done:
        add_score(user_id, 10)

    remaining = [lid for lid in LESSONS if lid not in get_stats(user_id)["lessons"]]
    if remaining:
        next_lesson = LESSONS[remaining[0]]
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        f"الدرس اللي بعده: {next_lesson['title']}",
                        callback_data=f"lesson:{remaining[0]}",
                    )
                ],
                [InlineKeyboardButton("🎯 التحديات العملية", callback_data="menu:challenges")],
                [InlineKeyboardButton("🏠 القائمة", callback_data="menu:home")],
            ]
        )
        tail = "و+10 نقط على الدرس." if newly_done else ""
        title = LESSONS[lesson_id]["title"]
        await update.effective_message.reply_text(
            f"خلصت «{title}» ✅ {tail}".strip(), reply_markup=keyboard
        )
    else:
        await update.effective_message.reply_text(
            "خلصت كل الدروس ✅ دلوقتي وقت التطبيق: التحديات العملية 🎯",
            reply_markup=challenges_menu(),
        )


# ---------------------------------------------------------------------------
# التحديات
# ---------------------------------------------------------------------------


async def start_challenge(update: Update, user_id: int, challenge_id: str) -> None:
    challenge = CHALLENGES[challenge_id]
    for message in challenge["brief"]:
        await update.effective_message.reply_text(message)

    if challenge["type"] == "mc":
        STATE[user_id] = {"kind": "challenge_mc", "challenge": challenge_id, "tries": 0}
        await update.effective_message.reply_text(
            challenge["ask"], reply_markup=options_menu(challenge["options"])
        )
    else:
        STATE[user_id] = {"kind": "challenge_text", "challenge": challenge_id, "tries": 0}
        await update.effective_message.reply_text(
            challenge["ask"] + "\n\n(اكتب الإجابة هنا في الشات.)"
        )


async def complete_challenge(update: Update, user_id: int, challenge_id: str) -> None:
    challenge = CHALLENGES[challenge_id]
    STATE.pop(user_id, None)
    newly_done = mark_done("challenges_done", user_id, challenge_id)
    points = challenge["points"]
    if newly_done:
        add_score(user_id, points)

    done_count = len(get_stats(user_id)["challenges"])
    keyboard = (
        challenges_menu()
        if done_count < len(CHALLENGES)
        else InlineKeyboardMarkup(
            [[InlineKeyboardButton("🏠 القائمة الرئيسية", callback_data="menu:home")]]
        )
    )
    tail = f" خدت +{points} نقطة." if newly_done else " (كنت خدت نقطها قبل كده.)"
    await update.effective_message.reply_text(
        f"إجابة صح ✅\n{challenge['explain']}{tail}", reply_markup=keyboard
    )
    if done_count >= len(CHALLENGES):
        await update.effective_message.reply_text(NEXT_STEPS)


async def challenge_wrong(update: Update, user_id: int, challenge: dict[str, Any]) -> None:
    state = STATE.get(user_id)
    tries = (state or {}).get("tries", 0) + 1
    if state is not None:
        state["tries"] = tries

    if tries < 2:
        await update.effective_message.reply_text(
            f"لأ، مش هي. جرّب تاني.\n\n{hint_for(challenge)}"
        )
        if challenge["type"] == "mc":
            await update.effective_message.reply_text(
                challenge["ask"], reply_markup=options_menu(challenge["options"])
            )
    else:
        answer = (
            challenge["options"][challenge["correct"]]
            if challenge["type"] == "mc"
            else challenge["answers"][0]
        )
        STATE.pop(user_id, None)
        await update.effective_message.reply_text(
            f"الإجابة الصح: {answer}\n{challenge['explain']}\n\n"
            "التحدي مش محسوب، تقدر تعيده في أي وقت من قائمة التحديات.",
            reply_markup=challenges_menu(),
        )


def hint_for(challenge: dict[str, Any]) -> str:
    if challenge["type"] == "mc":
        return "اقرأ السؤال تاني: مين اللي بيديك الضمان إن الحاجة حقيقية؟"
    return challenge.get("hint", "راجع الخطوات من الأول.")


# ---------------------------------------------------------------------------
# الأزرار والرسايل
# ---------------------------------------------------------------------------


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    try:
        await query.answer()
    except Exception:  # noqa: BLE001 - زر قديم ممكن يكون انتهت صلاحيته
        log.debug("مش قادر أرد على الضغطة", exc_info=True)
    user = update.effective_user
    user_id = user.id
    ensure_user(user_id, user.username or "", user.first_name or "")
    data = query.data or ""

    if data == "menu:home":
        STATE.pop(user_id, None)
        await update.effective_message.reply_text(WELCOME, reply_markup=main_menu())
        return

    if data == "menu:challenges":
        STATE.pop(user_id, None)
        await update.effective_message.reply_text(
            "التحديات العملية 🎯\n\nكل تحدي فيه خطوات واضحة وموقع تدريب قانوني مجاني. "
            "ابدأ بالأسهل.",
            reply_markup=challenges_menu(),
        )
        return

    if data == "menu:progress":
        await update.effective_message.reply_text(
            progress_text(user_id), reply_markup=main_menu()
        )
        return

    if data.startswith("lesson:"):
        lesson_id = data.split(":", 1)[1]
        if lesson_id in LESSONS:
            await start_lesson(update, user_id, lesson_id)
        return

    if data.startswith("chal:"):
        challenge_id = data.split(":", 1)[1]
        if challenge_id in CHALLENGES:
            await start_challenge(update, user_id, challenge_id)
        return

    if data.startswith("ans:"):
        await handle_answer(update, user_id, data)
        return


async def handle_answer(update: Update, user_id: int, data: str) -> None:
    state = STATE.get(user_id)
    try:
        choice = int(data.split(":", 1)[1])
    except (IndexError, ValueError):
        return

    if not state or state["kind"] not in ("lesson", "challenge_mc"):
        await update.effective_message.reply_text(
            "مفيش سؤال مفتوح دلوقتي. اختار من القائمة 👇", reply_markup=main_menu()
        )
        return

    if state["kind"] == "lesson":
        lesson = LESSONS[state["lesson"]]
        question = lesson["questions"][state["q"]]
        if not 0 <= choice < len(question["options"]):
            return
        if choice == question["correct"]:
            add_score(user_id, 5)
            await update.effective_message.reply_text(
                f"صح ✅ +5 نقط\n{question['explain']}"
            )
        else:
            await update.effective_message.reply_text(
                f"لأ، الصح: {question['options'][question['correct']]}\n{question['explain']}"
            )
        state["q"] += 1
        await send_question(update, user_id)
        return

    challenge = CHALLENGES[state["challenge"]]
    if not 0 <= choice < len(challenge["options"]):
        return
    if choice == challenge["correct"]:
        await complete_challenge(update, user_id, state["challenge"])
    else:
        await challenge_wrong(update, user_id, challenge)


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    user_id = user.id
    ensure_user(user_id, user.username or "", user.first_name or "")
    text = update.effective_message.text or ""
    state = STATE.get(user_id)

    if state and state["kind"] == "challenge_text":
        challenge = CHALLENGES[state["challenge"]]
        if is_correct_text(challenge, text):
            await complete_challenge(update, user_id, state["challenge"])
        else:
            await challenge_wrong(update, user_id, challenge)
        return

    if state and state["kind"] == "lesson":
        await update.effective_message.reply_text(
            "جاوب من الأزرار اللي فوق 👆 أو /cancel لو عايز تخرج."
        )
        await send_question(update, user_id)
        return

    if state and state["kind"] == "challenge_mc":
        await update.effective_message.reply_text("اختار إجابة من الأزرار اللي فوق 👆")
        return

    await update.effective_message.reply_text(
        "اختار من القائمة 👇", reply_markup=main_menu()
    )


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    log.exception("خطأ غير متوقع", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "حصلت مشكلة مؤقتة. جرّب تاني، ولو كررت ابعت /start."
            )
        except Exception:  # noqa: BLE001 - ما نوقعش البوت عشان رسالة فشلت
            log.exception("فشل إرسال رسالة الخطأ")


# ---------------------------------------------------------------------------
# التشغيل
# ---------------------------------------------------------------------------


def get_token() -> str:
    token = os.environ.get(TOKEN_ENV, "").strip()
    if not token:
        print(
            "مفيش توكن!\n"
            f"لازم تحدد المتغير {TOKEN_ENV} قبل التشغيل، مثال:\n"
            f'  export {TOKEN_ENV}="123456:ABC-DEF..."\n'
            f"على ويندوز:  set {TOKEN_ENV}=123456:ABC-DEF...\n"
            "التوكن بتجيبه من @BotFather على تيليجرام.",
            file=sys.stderr,
        )
        raise SystemExit(1)
    return token


def build_app(token: str) -> Application:
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("progress", cmd_progress))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("cancel", cmd_cancel))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_error_handler(on_error)
    return app


def main() -> None:
    token = get_token()
    init_db()
    app = build_app(token)

    webhook_base = (
        os.environ.get("WEBHOOK_URL", "").strip()
        or os.environ.get("RENDER_EXTERNAL_URL", "").strip()
    ).rstrip("/")

    if webhook_base:
        port = int(os.environ.get("PORT", "10000"))
        path = "hook/" + hashlib.sha256(token.encode("utf-8")).hexdigest()[:24]
        log.info("تشغيل ويب هوك على بورت %s", port)
        app.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path=f"/{path}",
            webhook_url=f"{webhook_base}/{path}",
            allowed_updates=["message", "callback_query"],
        )
    else:
        # لو البوت كان شغال أونلاين قبل كده، لازم نشيل الويب هوك عشان الـ polling يشتغل
        try:
            asyncio.run(Bot(token).delete_webhook(drop_pending_updates=False))
        except Exception as exc:  # noqa: BLE001 - مش مشكلة لو فشلت، هنكمل polling
            log.warning("مش قادر أشيل الويب هوك القديم: %s", exc)
        log.info("تشغيل polling محلي")
        app.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
