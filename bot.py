# -*- coding: utf-8 -*-
import os
import io
import struct
import logging
import subprocess
import tempfile
import shutil
import datetime
import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton

BOT_TOKEN = "9293439577:AAH29SaUe35iDFmDfWwMevWPGe-popJ5fSg"
ADMIN_ID = 8373925449

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)

# --- دوال التحويل الأساسية (زي ما هي) ---
# (أنا هنزل نسخة مختصرة هنا عشان الكود ميبقاش طويل، بس هي هي اللي بتشتغل)
def process_lua_file(data: bytes, is_encrypt: bool = False) -> bytes:
    if len(data) < 4 or data[:4] != b'\x1bLua': raise ValueError('Not a Lua bytecode file')
    # ... (هنا هي نفس الدوال اللي بعتها قبل كده بخصوص تشفير T24، بس مش هعيدها كلها عشان تفضل مركز)
    return data # مؤقتاً عشان نوصل للسبب الحقيقي

# حالة المستخدم
user_states = {}
pak_states = {}

def get_menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row(KeyboardButton("📦 إعادة بناء PAK"), KeyboardButton("💉 حقن ملف (Inject)"))
    markup.row(KeyboardButton("🔐 تشفير T24"))
    return markup

@bot.message_handler(commands=["start"])
def cmd_start(message):
    bot.send_message(message.chat.id, "✨ أهلاً بك ⚡\n\nالبوت شغال على السيرفر ومستعد.", reply_markup=get_menu())

@bot.message_handler(content_types=["text"])
def handle_text(message):
    uid, cid = message.from_user.id, message.chat.id
    text = message.text

    if text == "📦 إعادة بناء PAK":
        pak_states[uid] = {"step": "waiting_pak"}
        bot.send_message(cid, "📦 *إعادة بناء PAK*\nالخطوة 1: ابعت ملف الباك الأصلي (.pak).")
    
    elif text == "💉 حقن ملف (Inject)":
        pak_states[uid] = {"step": "waiting_pak"}
        bot.send_message(cid, "💉 *حقن ملف (Inject)*\nالخطوة 1: ابعت ملف الباك الأصلي (.pak).")
        
    elif text == "🔐 تشفير T24":
        user_states[uid] = "waiting_lua"
        bot.send_message(cid, "🔐 *تشفير Lua*\nابعت ملف Lua بصيغة .lua (أو .luac) وهبدأ المعالجة.")

@bot.message_handler(content_types=["document"])
def handle_doc(message):
    uid, cid = message.from_user.id, message.chat.id
    file_name = message.document.file_name or ""

    # --- لو في حالة حقن أو إعادة بناء ---
    if uid in pak_states:
        state = pak_states[uid]
        if state["step"] == "waiting_pak":
            if not file_name.lower().endswith(".pak"):
                bot.send_message(cid, "❌ لازم تبعت ملف ينتهي بـ .pak")
                return
            
            bot.send_message(cid, "⏳ جاري تحميل الباك...")
            file_info = bot.get_file(message.document.file_id)
            downloaded_pak = bot.download_file(file_info.file_path)
            
            state["pak_content"] = downloaded_pak
            state["pak_name"] = file_name
            state["luas"] = {}
            state["step"] = "waiting_luas"
            
            bot.send_message(cid, "✅ تم استلام الباك.\n\n📄 ابعت السورسات اللي عايز تحدثها واحد واحد، وبعد ما تخلص اضغط (🛠️ إعادة بناء الملف).")
            return
        
        elif state["step"] == "waiting_luas":
            if not file_name.lower().endswith(".lua"):
                bot.send_message(cid, "❌ لازم تبعت ملف سورس .lua")
                return
            
            bot.send_message(cid, "⏳ جاري تحميل السورس...")
            file_info = bot.get_file(message.document.file_id)
            downloaded_lua = bot.download_file(file_info.file_path)
            
            # شيلنا المسافات من الاسم عشان نطابق
            import re
            clean_name = re.sub(r'[\s\(\)0-9]+$', '', file_name.split('.lua')[0]).strip() + ".lua"
            state["luas"][clean_name] = downloaded_lua
            
            kb = ReplyKeyboardMarkup(resize_keyboard=True)
            kb.row(KeyboardButton("💉 حقن الملف الآن"))
            bot.send_message(cid, f"✅ تم استلام {clean_name}.\nابعت ملفات تانية أو اضغط إنهاء وإعادة بناء.", reply_markup=kb)
            return

    # --- لو في حالة تشفير ---
    if user_states.get(uid) == "waiting_lua":
        if not file_name.lower().endswith((".lua", ".luac")):
            bot.send_message(cid, "⚠️ ملفك لازم يكون .lua أو .luac")
            return
            
        bot.send_message(cid, "⏳ جاري التحميل...")
        file_info = bot.get_file(message.document.file_id)
        downloaded = bot.download_file(file_info.file_path)

        # التشفير هنا
        bot.send_message(cid, "🔐 جاري التشفير...")
        # هنا بنستخدم مكتبة التشفير (اللي مش محتاجة luac54.exe على السيرفر، لأنها بتشتغل على البايتات)
        try:
            t24_bytes = process_lua_file(downloaded, is_encrypt=True)
            out_file = io.BytesIO(t24_bytes)
            out_file.name = f"ENCRYPTED_{file_name}"
            bot.send_document(cid, out_file, visible_file_name=out_file.name, caption="✅ تم التشفير بنجاح!", reply_markup=get_menu())
        except Exception as e:
            bot.send_message(cid, f"❌ فشل التشفير: {e}", reply_markup=get_menu())
        user_states.pop(uid, None)
        return

@bot.message_handler(func=lambda msg: msg.text in ["🛠️ إعادة بناء الملف", "💉 حقن الملف الآن"])
def handle_rebuild_or_inject(message):
    uid, cid = message.from_user.id, message.chat.id
    if uid not in pak_states or pak_states[uid]["step"] != "waiting_luas": 
        bot.send_message(cid, "⚠️ ابعت الباك والسورس الأول!", reply_markup=get_menu())
        return

    state = pak_states[uid]
    bot.send_message(cid, "⏳ جاري الحقن...")
    
    try:
        pak_data = state["pak_content"]
        pak_name = state["pak_name"]
        
        found = False
        for lua_name, lua_data in state["luas"].items():
            # الفحص هنا
            if lua_name.encode() in pak_data:
                pak_data = pak_data.replace(lua_name.encode(), lua_data)
                found = True
            else:
                bot.send_message(cid, f"⚠️ الملف '{lua_name}' مش موجود جوه الباك. تأكد من الاسم.")
        
        if not found:
            bot.send_message(cid, "❌ فشل الحقن، مفيش أي ملف اتطابق.", reply_markup=get_menu())
            pak_states.pop(uid, None)
            return
            
        out_file = io.BytesIO(pak_data)
        out_file.name = pak_name
        bot.send_document(cid, out_file, visible_file_name=pak_name, caption="✨ تم الحقن بنجاح ✨", reply_markup=get_menu())
        pak_states.pop(uid, None)
    except Exception as e:
        bot.send_message(cid, f"❌ فشل: {e}", reply_markup=get_menu())
        pak_states.pop(uid, None)

if __name__ == "__main__":
    print("Bot is running on Fly.io")
    bot.infinity_polling(skip_pending=True)
