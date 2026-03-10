import os
import logging
import random
from telegram import Update, ChatPermissions
from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    CommandHandler,
    filters,
    ContextTypes,
)
from datetime import datetime, timedelta

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
TOKEN = os.environ.get("BOT_TOKEN")

warnings = {}
games = {}

QUESTIONS = [
    "كم عدد أركان الإسلام؟",
    "ما اسم والدة النبي محمد ﷺ؟",
    "ما عاصمة المملكة العربية السعودية؟",
    "في أي سنة فُتحت مكة المكرمة؟",
    "ما أطول سورة في القرآن الكريم؟",
    "كم عدد أنبياء الله المذكورين في القرآن؟",
    "ما اسم أول مسجد بُني في الإسلام؟",
    "ما عاصمة مصر؟",
    "في أي دولة يقع برج خليفة؟",
    "ما أكبر محيط في العالم؟",
    "ما عاصمة تركيا؟",
    "ما أكبر دولة في العالم من حيث المساحة؟",
    "في أي قارة تقع دولة البرازيل؟",
    "ما عاصمة اليابان؟",
    "كم عدد ركعات صلاة الفجر؟",
    "ما اسم أطول نهر في العالم؟",
    "كم عدد أيام السنة الميلادية؟",
    "ما أول سورة في القرآن الكريم؟",
    "كم عدد أشهر السنة الهجرية؟",
    "ما عاصمة فرنسا؟",
]

async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    admins = await context.bot.get_chat_administrators(chat_id)
    return any(admin.user.id == user_id for admin in admins)

async def unmute_job(context: ContextTypes.DEFAULT_TYPE):
    chat_id = context.job.data["chat_id"]
    user_id = context.job.data["user_id"]
    user_name = context.job.data["user_name"]
    try:
        permissions = ChatPermissions(
            can_send_messages=True, can_send_media_messages=True,
            can_send_polls=True, can_send_other_messages=True
        )
        await context.bot.restrict_chat_member(chat_id, user_id, permissions=permissions)
        await context.bot.send_message(
            chat_id,
            f"⏰ انتهت مدة الكتم على {user_name}!\nلم يجب على السؤال في الوقت المحدد 😄"
        )
    except Exception as e:
        logging.error(f"Unmute error: {e}")
    finally:
        if chat_id in games:
            games[chat_id]["active"] = False

async def handle_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()
    chat_id = update.effective_chat.id
    user = update.effective_user
    reply = update.message.reply_to_message

    # ========================
    # 🛡 الإدارة
    # ========================
    if text == "حظر":
        if not await is_admin(update, context): await update.message.reply_text("❌ للأدمن فقط!"); return
        if not reply: await update.message.reply_text("⚠️ رد على رسالة المستخدم"); return
        u = reply.from_user
        await context.bot.ban_chat_member(chat_id, u.id)
        await update.message.reply_text(f"🚫 تم حظر {u.first_name}!")

    elif text == "رفع الحظر":
        if not await is_admin(update, context): await update.message.reply_text("❌ للأدمن فقط!"); return
        if not reply: await update.message.reply_text("⚠️ رد على رسالة المستخدم"); return
        u = reply.from_user
        await context.bot.unban_chat_member(chat_id, u.id)
        await update.message.reply_text(f"✅ تم رفع الحظر عن {u.first_name}!")

    elif text == "كتم":
        if not await is_admin(update, context): await update.message.reply_text("❌ للأدمن فقط!"); return
        if not reply: await update.message.reply_text("⚠️ رد على رسالة المستخدم"); return
        u = reply.from_user
        until = datetime.now() + timedelta(hours=1)
        await context.bot.restrict_chat_member(chat_id, u.id, permissions=ChatPermissions(can_send_messages=False), until_date=until)
        await update.message.reply_text(f"🔇 تم كتم {u.first_name} ساعة!")

    elif text == "رفع الكتم":
        if not await is_admin(update, context): await update.message.reply_text("❌ للأدمن فقط!"); return
        if not reply: await update.message.reply_text("⚠️ رد على رسالة المستخدم"); return
        u = reply.from_user
        perms = ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_polls=True, can_send_other_messages=True)
        await context.bot.restrict_chat_member(chat_id, u.id, permissions=perms)
        await update.message.reply_text(f"🔊 تم رفع الكتم عن {u.first_name}!")

    elif text == "طرد":
        if not await is_admin(update, context): await update.message.reply_text("❌ للأدمن فقط!"); return
        if not reply: await update.message.reply_text("⚠️ رد على رسالة المستخدم"); return
        u = reply.from_user
        await context.bot.ban_chat_member(chat_id, u.id)
        await context.bot.unban_chat_member(chat_id, u.id)
        await update.message.reply_text(f"👢 تم طرد {u.first_name}!")

    elif text == "تحذير":
        if not await is_admin(update, context): await update.message.reply_text("❌ للأدمن فقط!"); return
        if not reply: await update.message.reply_text("⚠️ رد على رسالة المستخدم"); return
        u = reply.from_user
        key = f"{chat_id}_{u.id}"
        warnings[key] = warnings.get(key, 0) + 1
        count = warnings[key]
        if count >= 3:
            await context.bot.ban_chat_member(chat_id, u.id)
            warnings[key] = 0
            await update.message.reply_text(f"🚫 {u.first_name} وصل 3 تحذيرات وتم حظره!")
        else:
            await update.message.reply_text(f"⚠️ تحذير لـ {u.first_name} - التحذيرات: {count}/3")

    elif text == "القواعد":
        await update.message.reply_text("📜 قواعد المجموعة:\n\n1️⃣ الاحترام المتبادل\n2️⃣ ممنوع السبّ\n3️⃣ ممنوع الإعلانات\n4️⃣ ممنوع السبام\n\n⚠️ مخالفة القواعد = تحذير ثم حظر!")

    elif text == "معلومات":
        chat = update.effective_chat
        count = await context.bot.get_chat_member_count(chat.id)
        await update.message.reply_text(f"ℹ️ المجموعة:\n📛 {chat.title}\n🆔 {chat.id}\n👥 الأعضاء: {count}")

    elif text == "الايدي":
        if reply:
            u = reply.from_user
            await update.message.reply_text(f"🆔 آيدي {u.first_name}: `{u.id}`", parse_mode="Markdown")
        else:
            await update.message.reply_text(f"🆔 آيديك: `{user.id}`", parse_mode="Markdown")

    elif text == "انهاء":
        if chat_id in games and games[chat_id].get("active"):
            if await is_admin(update, context) or user.id == games[chat_id]["starter_id"]:
                games[chat_id]["active"] = False
                await update.message.reply_text("✅ تم إنهاء اللعبة!")
            else:
                await update.message.reply_text("❌ فقط الأدمن أو من بدأ اللعبة يمكنه إنهاؤها!")
        else:
            await update.message.reply_text("⚠️ لا توجد لعبة جارية!")

    # ========================
    # 🎮 بدء الألعاب
    # ========================
    elif text == "احكام":
        if chat_id in games and games[chat_id].get("active"):
            await update.message.reply_text("⚠️ يوجد لعبة جارية!\nاكتب انهاء أولاً."); return
        games[chat_id] = {
            "active": True, "type": "احكام",
            "starter_id": user.id, "starter_name": user.first_name,
            "players": [{"id": user.id, "name": user.first_name}],
            "phase": "joining",
        }
        await update.message.reply_text(
            f"⚖️ بدأت لعبة الأحكام!\n\n"
            f"• تم بداء اللعبة وتم تسجيلك {user.first_name} .\n"
            f"• اللي يبيلعب يرسل ( انا ) ."
        )

    elif text == "عقاب":
        if chat_id in games and games[chat_id].get("active"):
            await update.message.reply_text("⚠️ يوجد لعبة جارية!\nاكتب انهاء أولاً."); return
        games[chat_id] = {
            "active": True, "type": "عقاب",
            "starter_id": user.id, "starter_name": user.first_name,
            "players": [{"id": user.id, "name": user.first_name}],
            "phase": "joining",
            "punished_id": None,
        }
        await update.message.reply_text(
            f"😈 بدأت لعبة العقاب!\n\n"
            f"• تم بداء اللعبة وتم تسجيلك {user.first_name} .\n"
            f"• اللي يبيلعب يرسل ( انا ) ."
        )

    elif text == "زواج":
        if not reply:
            await update.message.reply_text("⚠️ رد على رسالة الشخص الذي تريد الزواج منه!"); return
        user2 = reply.from_user
        if user.id == user2.id:
            await update.message.reply_text("😂 لا يمكنك الزواج من نفسك!"); return
        if user2.is_bot:
            await update.message.reply_text("😂 لا يمكنك الزواج من بوت!"); return
        m1 = f"[{user.first_name}](tg://user?id={user.id})"
        m2 = f"[{user2.first_name}](tg://user?id={user2.id})"
        await update.message.reply_text(
            f"💍 تم عقد الزواج!\n\n"
            f"🤵 العريس: {m1}\n"
            f"👰 العروسة: {m2}\n\n"
            f"🎊 مبروك! أصبح {m2} زوجتك يا {user.first_name}\n"
            f"بالرفاه والبنين! 🌹",
            parse_mode="Markdown"
        )

    # ========================
    # 🎮 منطق الألعاب الجارية
    # ========================
    elif chat_id in games and games[chat_id].get("active"):
        game = games[chat_id]

        # --- مرحلة الانضمام ---
        if game["phase"] == "joining":

            if text == "انا":
                if any(p["id"] == user.id for p in game["players"]):
                    await update.message.reply_text("• انت مضاف من قبل .")
                else:
                    game["players"].append({"id": user.id, "name": user.first_name})
                    await update.message.reply_text(
                        f"• تم ضافتك للعبة .\n"
                        f"• للانتهاء يرسل نعم اللي بداء اللعبة ."
                    )

            elif text == "نعم":
                if user.id != game["starter_id"]:
                    await update.message.reply_text("❌ فقط من بدأ اللعبة يمكنه تشغيلها!"); return
                if len(game["players"]) < 2:
                    await update.message.reply_text("⚠️ يجب أن ينضم لاعب واحد على الأقل غيرك!"); return

                # ===== تنفيذ احكام =====
                if game["type"] == "احكام":
                    chosen = random.sample(game["players"], 2)
                    hakim = chosen[0]
                    mahkoom = chosen[1]
                    games[chat_id]["active"] = False
                    m_hakim = f"[{hakim['name']}](tg://user?id={hakim['id']})"
                    m_mahkoom = f"[{mahkoom['name']}](tg://user?id={mahkoom['id']})"
                    await update.message.reply_text(
                        f"⚖️ نتيجة لعبة الأحكام!\n\n"
                        f"👨‍⚖️ الحاكم: {m_hakim}\n"
                        f"😬 المحكوم: {m_mahkoom}\n\n"
                        f"على {hakim['name']} إصدار الحكم الآن! 😄",
                        parse_mode="Markdown"
                    )

                # ===== تنفيذ عقاب =====
                elif game["type"] == "عقاب":
                    punished = random.choice(game["players"])
                    question = random.choice(QUESTIONS)
                    game["phase"] = "answering"
                    game["punished_id"] = punished["id"]
                    game["punished_name"] = punished["name"]
                    game["question"] = question

                    until = datetime.now() + timedelta(minutes=3)
                    try:
                        await context.bot.restrict_chat_member(
                            chat_id, punished["id"],
                            permissions=ChatPermissions(can_send_messages=False),
                            until_date=until
                        )
                    except Exception as e:
                        logging.error(f"Mute error: {e}")

                    m_punished = f"[{punished['name']}](tg://user?id={punished['id']})"
                    await update.message.reply_text(
                        f"😈 نتيجة لعبة العقاب!\n\n"
                        f"🎯 الشخص المعاقب: {m_punished}\n\n"
                        f"🔇 تم كتمه لمدة 3 دقائق\n"
                        f"حتى يجاوب السؤال:\n\n"
                        f"❓ {question}",
                        parse_mode="Markdown"
                    )

                    context.job_queue.run_once(
                        unmute_job, 180,
                        data={"chat_id": chat_id, "user_id": punished["id"], "user_name": punished["name"]},
                        name=f"unmute_{chat_id}"
                    )

        # --- مرحلة الإجابة (عقاب) ---
        elif game["phase"] == "answering" and user.id == game.get("punished_id"):
            punished_name = game["punished_name"]
            jobs = context.job_queue.get_jobs_by_name(f"unmute_{chat_id}")
            for job in jobs:
                job.schedule_removal()
            try:
                perms = ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_polls=True, can_send_other_messages=True)
                await context.bot.restrict_chat_member(chat_id, user.id, permissions=perms)
            except Exception as e:
                logging.error(f"Unmute error: {e}")
            games[chat_id]["active"] = False
            await update.message.reply_text(f"✅ أجاب {punished_name} على السؤال!\nتم رفع الكتم 🎉")

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 مرحباً!\n\n"
        "🛡 الإدارة:\n"
        "حظر • رفع الحظر • كتم • رفع الكتم • طرد • تحذير\n\n"
        "🎮 الألعاب:\n"
        "• احكام\n• عقاب\n• زواج (رد على شخص)\n\n"
        "📊 معلومات:\n"
        "القواعد • معلومات • الايدي • انهاء"
    )

async def welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    for member in update.message.new_chat_members:
        if not member.is_bot:
            await update.message.reply_text(f"👋 أهلاً {member.first_name}!\nاكتب القواعد لمعرفة قواعد المجموعة 📜")

def main():
    if not TOKEN:
        print("❌ BOT_TOKEN غير موجود!"); return
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", start_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_messages))
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome))
    print("✅ البوت يعمل الآن...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
