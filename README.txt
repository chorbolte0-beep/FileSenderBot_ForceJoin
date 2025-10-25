README - Filedenede_bot (Render/GitHub deploy)
============================================

Contents:
  - bot.py
  - requirements.txt

Quick deploy (Render):
1. Create a new GitHub repo and upload these two files.
2. On Render.com create a new Web Service -> connect to your repo.
3. Set the start command to: python3 bot.py
4. Under Environment -> Environment Variables, set:
     BOT_TOKEN = (your bot token)
     CHANNEL_ID = -1003227118529
     OWNER_ID = 1068368790
5. Deploy. After deploy open your bot in Telegram and test.

Notes & Security:
- Keep your BOT_TOKEN secret. If leaked, revoke it on @BotFather immediately.
- This bot stores file_ids only in memory (not persistent). If Render restarts, mapping resets.
- Owner uploads are permanent (in-memory) until process restarts. Non-owner uploads expire after 30 minutes.
- To make storage persistent, replace in-memory store with a small DB or JSON file (instructions not included here by default).
