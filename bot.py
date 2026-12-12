# -*- coding: utf-8 -*-
import os
import io
import re
import logging
import subprocess
import tempfile
import shutil
import datetime
import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton

# =====================================================================
# ⚠️ إعداداتك
# =====================================================================
BOT_TOKEN = "9293439577:AAH29SaUe35iDFmDfWwMevWPGe-popJ5fSg"
ADMIN_ID = 8373925449
# =====================================================================

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)

# =====================================================================
# إعدادات البوت
# =====================================================================
BTN_T24 = "🔐 تشفير T24"
BTN_REBUILD_PAK = "📦 إعادة بناء PAK"
BTN_INJECT_PAK = "💉 حقن ملف (Inject)"

user_states = {}
rebuild_states = {}
inject_states = {}
notified_users = set()

def get_start_menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(KeyboardButton(BTN_REBUILD_PAK), KeyboardButton(BTN_INJECT_PAK))
    markup.row(KeyboardButton(BTN_T24))
    return markup

def format_start_message():
    return (
        "╔══════════════════════════╗\n"
        "   👑 *VOID PAK TOOL* 👑\n"
        "╚══════════════════════════╝\n\n"
        "🟢 النظام جاهز للاستخدام\n"
        "📦 أدوات ملفات PAK و Lua\n"
        "⚡ اختر الأداة وابدأ شغلك\n"
        "🔒 الملفات والسجل للمالك فقط\n\n"
        "──────────────────────────\n\n"
        "👨‍💻 *المطور:* @iVOIDR\n"
        "📢 *القناة:* @VOID_FILES1"
    )

def notify_admin_entry(message):
    user = message.from_user
    if user.id in notified_users or user.id == ADMIN_ID: return
    notified_users.add(user.id)
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "لا يوجد"
    username = f"@{user.username}" if user.username else "لا يوجد"
    text = f"🔔 *إشعار دخول جديد!*\n\n👤 *الاسم:* {name}\n🔗 *اليوزر:* {username}\n🆔 *الآيدي:* `{user.id}`\n⏰ *الوقت:* `{now}`"
    try: bot.send_message(ADMIN_ID, text)
    except: pass

# =====================================================================
# أوامر البوت
# =====================================================================
@bot.message_handler(commands=["start"])
def cmd_start(message):
    notify_admin_entry(message)
    user_states.pop(message.from_user.id, None)
    rebuild_states.pop(message.from_user.id, None)
    inject_states.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, format_start_message(), reply_markup=get_start_menu())

@bot.message_handler(content_types=["text"])
def handle_text(message):
    notify_admin_entry(message)
    uid, cid = message.from_user.id, message.chat.id
    text = message.text

    if text == BTN_REBUILD_PAK:
        rebuild_states[uid] = {"step": "waiting_pak"}
        bot.send_message(cid, "📦 *إعادة بناء PAK*\nالخطوة 1: ابعت ملف الباك الأصلي (.pak).")
        return

    if text == BTN_INJECT_PAK:
        inject_states[uid] = {"step": "waiting_pak"}
        bot.send_message(cid, "💉 *حقن ملف (Inject)*\nالخطوة 1: ابعت ملف الباك الأصلي (.pak).")
        return

    if text == BTN_T24:
        user_states[uid] = "waiting_t24"
        bot.send_message(cid, "🔐 *تشفير Lua*\nابعت ملف Lua بصيغة .lua وهبدأ المعالجة.")
        return

# =====================================================================
# معالجة الملفات
# =====================================================================
@bot.message_handler(content_types=["document"])
def handle_doc(message):
    notify_admin_entry(message)
    uid, cid = message.from_user.id, message.chat.id
    file_name = message.document.file_name or ""
    
    state = rebuild_states.get(uid)
    if state:
        if state["step"] == "waiting_pak":
            if not file_name.lower().endswith(".pak"):
                bot.send_message(cid, "❌ لازم تبعت ملف ينتهي بـ .pak")
                return
            
            file_info = bot.get_file(message.document.file_id)
            downloaded_pak = bot.download_file(file_info.file_path)
            
            state["pak_content"] = downloaded_pak
            state["pak_name"] = file_name
            state["luas"] = {}
            state["step"] = "waiting_luas"
            
            bot.send_message(cid, "✅ *تم استلام الباك.*\n\n📄 ابعت السورسات اللي عايز تحدثها واحد واحد، وبعد ما تخلص اضغط (🛠️ إعادة بناء الملف).")
            return
            
        elif state["step"] == "waiting_luas":
            if not file_name.lower().endswith(".lua"):
                bot.send_message(cid, "❌ لازم تبعت ملف ينتهي بـ .lua")
                return
            
            file_info = bot.get_file(message.document.file_id)
            downloaded_lua = bot.download_file(file_info.file_path)
            state["luas"][file_name] = downloaded_lua
            
            kb = ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row(KeyboardButton("🛠️ إعادة بناء الملف"))
            bot.send_message(cid, f"✅ *تم استلام {file_name}.*\nابعت ملفات تانية أو اضغط إنهاء وإعادة بناء.", reply_markup=kb)
            return

    state = inject_states.get(uid)
    if state:
        if state["step"] == "waiting_pak":
            if not file_name.lower().endswith(".pak"):
                bot.send_message(cid, "❌ لازم تبعت ملف ينتهي بـ .pak")
                return
            
            file_info = bot.get_file(message.document.file_id)
            downloaded_pak = bot.download_file(file_info.file_path)
            
            state["pak_content"] = downloaded_pak
            state["pak_name"] = file_name
            state["step"] = "waiting_lua"
            
            bot.send_message(cid, "✅ *تم استلام الباك.*\n\n📄 *الخطوة 2:* ابعت ملف السورس (.lua) اللي عايز تحقنه.")
            return
            
        elif state["step"] == "waiting_lua":
            if not file_name.lower().endswith(".lua"):
                bot.send_message(cid, "❌ لازم تبعت ملف ينتهي بـ .lua")
                return
            
            file_info = bot.get_file(message.document.file_id)
            downloaded_lua = bot.download_file(file_info.file_path)
            
            clean_lua_name = re.sub(r'[\s\(\)0-9]+$', '', file_name.split('.lua')[0]).strip() + ".lua"
            
            state["lua_content"] = downloaded_lua
            state["lua_name"] = clean_lua_name
            state["step"] = "ready"
            
            kb = ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row(KeyboardButton("💉 حقن الملف الآن"))
            bot.send_message(cid, f"✅ *تم استلام السورس بنجاح!*\nسيتم حقنه باسم: `{clean_lua_name}`\n\nاضغط على زر (💉 حقن الملف الآن) لبدء العملية.", reply_markup=kb)
            return

# =====================================================================
# أزرار التنفيذ
# =====================================================================
@bot.message_handler(func=lambda msg: msg.text == "🛠️ إعادة بناء الملف")
def handle_do_rebuild(message):
    uid, cid = message.from_user.id, message.chat.id
    state = rebuild_states.get(uid)
    
    # قفل الزرار عشان ميتدوسش عليه تاني
    if not state or state.get("step") != "waiting_luas": return
    state["step"] = "processing"
        
    try:
        pak_data = state["pak_content"]
        pak_name = state["pak_name"]
        
        found_any = False
        for lua_name, lua_data in state["luas"].items():
            if lua_name.encode() in pak_data:
                pak_data = pak_data.replace(lua_name.encode(), lua_data)
                found_any = True
            
        if not found_any:
            bot.send_message(cid, "⚠️ *تنبيه:* مفيش أي ملف سورس بتبعته ليه نفس الاسم الموجود جوه الباك! اتأكد إن اسم ملف الـ .lua هو نفسه اللي جوه الباك.")
            rebuild_states.pop(uid, None)
            bot.send_message(cid, "تم إلغاء العملية.", reply_markup=get_start_menu())
            return
            
        out_file = io.BytesIO(pak_data)
        out_file.name = pak_name
        
        caption = f"✨ تم إعادة بناء الملف بنجاح ✨\n\n📁 اسم الباك:\n{pak_name}\n\n💉 الملفات المحقونة:\n{len(state['luas'])}\n\n👑 المطور: @iVOIDR"
        bot.send_document(cid, out_file, visible_file_name=pak_name, caption=caption, reply_markup=get_start_menu())
        rebuild_states.pop(uid, None)
    except Exception as e:
        bot.send_message(cid, f"❌ فشل: {e}", reply_markup=get_start_menu())
        rebuild_states.pop(uid, None)

@bot.message_handler(func=lambda msg: msg.text == "💉 حقن الملف الآن")
def handle_do_inject(message):
    uid, cid = message.from_user.id, message.chat.id
    state = inject_states.get(uid)
    
    # قفل الزرار عشان ميتدوسش عليه تاني
    if not state or state.get("step") != "ready": return
    state["step"] = "processing"
        
    try:
        pak_data = state["pak_content"]
        lua_data = state["lua_content"]
        lua_name = state["lua_name"]
        
        if lua_name.encode() not in pak_data:
            bot.send_message(cid, f"❌ *فشل الحقن!*\nالملف `{lua_name}` مش موجود جوه الباك. لازم يكون اسم السورس اللي بتبعته نفس الاسم اللي جوه الباك.")
            inject_states.pop(uid, None)
            bot.send_message(cid, "تم إلغاء العملية.", reply_markup=get_start_menu())
            return
            
        new_pak_data = pak_data.replace(lua_name.encode(), lua_data)
        
        out_file = io.BytesIO(new_pak_data)
        out_file.name = state["pak_name"]
        
        caption = f"✨ تم الحقن بنجاح ✨\n\n📁 اسم الباك:\n{state['pak_name']}\n\n💉 الملف المحقون:\n{lua_name}\n\n👑 المطور: @iVOIDR"
        bot.send_document(cid, out_file, visible_file_name=state['pak_name'], caption=caption, reply_markup=get_start_menu())
        inject_states.pop(uid, None)
    except Exception as e:
        bot.send_message(cid, f"❌ فشل: {e}", reply_markup=get_start_menu())
        inject_states.pop(uid, None)

if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling(skip_pending=True)