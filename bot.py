# bot.py
# File: bot.py
# Description: Linkfy-style Telegram bot — handles photos & videos, generates share links,
# and auto-deletes delivered copies after 30 minutes for non-owner uploads.
# WARNING: This file contains your bot token and IDs as provided. Keep it private.

import time
import threading
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ----------------- CONFIG (already filled) -----------------
BOT_TOKEN = "8360416867:AAG5ru0Tm9i3ObaMs6A9-5EAu2-b5sO_YDo"
CHANNEL_ID = -1003227118529
OWNER_ID = 1068368790
BOT_USERNAME = "Filedenede_bot"  # without @
# -----------------------------------------------------------

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# In-memory store: key -> (file_id, ts, owner_flag, content_type)
saved_items = {}

def make_key(msg):
    # unique key based on message id and time
    return f"k{msg.message_id}_{int(time.time()) % 1000000}"

# Helper: create share link
def share_link_for(key):
    return f"https://t.me/{BOT_USERNAME}?start={key}"

# Send item (photo/video) to user and schedule deletion if needed
def deliver_and_schedule(chat_id, key):
    entry = saved_items.get(key)
    if not entry:
        bot.send_message(chat_id, "⚠️ Video/photo expired or invalid link.")
        return
    file_id, ts, owner_flag, ctype = entry
    try:
        if ctype == 'photo':
            sent = bot.send_photo(chat_id, file_id)
        else:
            sent = bot.send_video(chat_id, file_id)
    except Exception as e:
        bot.send_message(chat_id, f"❌ Failed to send media: {e}")
        return

    # If uploader wasn't owner, delete the message after 30 minutes
    if not owner_flag:
        def delete_later(c, m_id):
            time.sleep(30 * 60)
            try:
                bot.delete_message(c, m_id)
            except Exception:
                pass
        threading.Thread(target=delete_later, args=(sent.chat.id, sent.message_id), daemon=True).start()

# /start handler for deep links
@bot.message_handler(commands=['start'])
def handle_start(message):
    args = message.text.split()
    if len(args) > 1:
        key = args[1]
        deliver_and_schedule(message.chat.id, key)
    else:
        bot.send_message(message.chat.id, "👋 Welcome! Use a valid link to get the media.")

# Handler for photos and videos received in private chat (owner or others)
@bot.message_handler(content_types=['photo', 'video'])
def handle_media(message):
    user_id = message.from_user.id if message.from_user else None
    owner_flag = (user_id == OWNER_ID) or (message.chat and message.chat.id == CHANNEL_ID)

    # choose file_id: for photo Telegram sends list of sizes; pick last
    if message.content_type == 'photo':
        file_id = message.photo[-1].file_id
        ctype = 'photo'
    else:
        file_id = message.video.file_id
        ctype = 'video'

    key = make_key(message)
    saved_items[key] = (file_id, time.time(), owner_flag, ctype)
    link = share_link_for(key)

    # reply with link and inline button
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔗 Open link", url=link))

    # Inform uploader (owner gets note that it's permanent)
    if owner_flag:
        bot.reply_to(message, f"✅ Saved (owner). Share link: {link}\nOwner copy is permanent.", reply_markup=markup)
    else:
        bot.reply_to(message, f"✅ Saved. Share link: {link}\nDelivered copies will auto-delete after 30 minutes.", reply_markup=markup)

# channel_post handler: if bot is admin in the channel, it will receive channel posts here
@bot.channel_post_handler(content_types=['photo', 'video'])
def handle_channel_post(post):
    # channel posts do not have from_user; treat as owner uploads
    if hasattr(post, 'photo') or hasattr(post, 'video'):
        class Dummy: pass
        dummy_msg = Dummy()
        dummy_msg.message_id = post.message_id
        dummy_msg.chat = post.chat if hasattr(post, 'chat') else None
        dummy_msg.from_user = None
        # reuse handle_media logic
        if post.photo:
            file_id = post.photo[-1].file_id
            ctype = 'photo'
        else:
            file_id = post.video.file_id
            ctype = 'video'
        key = f"k{post.message_id}_{int(time.time()) % 1000000}"
        saved_items[key] = (file_id, time.time(), True, ctype)
        # notify owner via DM
        try:
            bot.send_message(OWNER_ID, f"✅ Channel media saved. Link: {share_link_for(key)}")
        except Exception:
            pass

# Background cleaner: expire non-owner items after 30 minutes
def cleaner_loop():
    while True:
        try:
            now = time.time()
            to_del = []
            for k,(fid,ts,owner_flag,ctype) in list(saved_items.items()):
                if (not owner_flag) and (now - ts > 30*60):
                    to_del.append(k)
            for k in to_del:
                del saved_items[k]
            time.sleep(30)
        except Exception:
            time.sleep(10)

threading.Thread(target=cleaner_loop, daemon=True).start()

# Robust polling with exponential backoff
def run():
    backoff = 1
    while True:
        try:
            print("Bot running...")
            bot.polling(non_stop=True, timeout=60)
        except Exception as e:
            print("Polling error:", e)
            time.sleep(backoff)
            backoff = min(backoff*2, 300)
        else:
            backoff = 1

if __name__ == '__main__':
    run()
