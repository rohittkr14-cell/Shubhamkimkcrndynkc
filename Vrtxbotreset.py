#!/usr/bin/env python3
# =============================================================================
# VORTEX BOT v3.0 - FAST + PRIVATE CHANNEL SUPPORT
# Instagram Password Reset via Telegram
# By @xtxz7 | @kai_olds | @louis_olds
# =============================================================================

import os, sys, time, random, string, json, uuid, re, asyncio
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

# ─── AUTO INSTALL ──────────────────────────────────────────────────────────
try:
    import requests
    from telethon import TelegramClient, events, Button
    from telethon.sessions import StringSession
except ImportError:
    os.system("pip install requests telethon --upgrade -q")
    import requests
    from telethon import TelegramClient, events, Button
    from telethon.sessions import StringSession

# ═══════════════════════════════════════════════════════════════════════════
# PART 1 - CONFIG + INSTAGRAM ENGINE
# ═══════════════════════════════════════════════════════════════════════════

API_ID = 35964213
API_HASH = "49f6f929d59ba8c565c498015a48adb1"
BOT_TOKEN = "8740023572:AAG7uv_9GeiNxRxMIjhtJpnhao4DkqUKBLg"
ADMIN_IDS = [7691071175]
CONFIG_FILE = "channels_config.json"

# ─── DEFAULT CHANNELS ────────────────────────────────────────────────────
CHANNELS = {
    1: {
        "type": "public",
        "link": "https://t.me/vrtxportal",
        "username": "@vrtxportal",
        "invite_link": "https://t.me/vrtxportal"
    }
}

user_state = {}
user_tokens = {}
user_chat_ids = {}
executor = ThreadPoolExecutor(max_workers=20)

P = '\033[35m'; G = '\033[92m'; Y = '\033[1;33m'; Z = '\033[1;31m'
B = '\033[94m'; N = '\033[1;37m'; J = '\033[2;36m'; E = '\033[38;5;208m'

def load_channels():
    global CHANNELS
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE) as f:
                for k, v in json.load(f).items():
                    if "type" not in v: v["type"]="public"; v["invite_link"]=v.get("link","")
                    CHANNELS[int(k)] = v
        except: pass
    save_channels()

def save_channels():
    with open(CONFIG_FILE,"w") as f: json.dump({str(k):v for k,v in CHANNELS.items()},f,indent=2)

load_channels()

# ─── FAST: SYNCHRONOUS CHANNEL CHECK (Direct Bot API) ─────────────────────
# Bot API hamesha correct result deta hai, Telethon ke get_participants() se better
def check_user_channels_sync(user_id):
    """SYNC channel check - fastest possible, bypasses asyncio overhead"""
    not_joined = []
    
    for idx, ch_data in CHANNELS.items():
        username = ch_data.get("username","").lstrip("@")
        if not username:
            not_joined.append(idx)
            continue
        
        try:
            # Direct Bot API call - fastest method
            r = requests.get(
                f"https://api.telegram.org/bot{BOT_TOKEN}/getChatMember",
                params={"chat_id": f"@{username}", "user_id": user_id},
                timeout=4
            )
            data = r.json()
            
            if data.get("ok"):
                status = data["result"]["status"]
                # Member, admin, creator = joined
                # Left, kicked = not joined
                # Restricted = technically still in channel
                if status in ("member", "administrator", "creator", "restricted"):
                    continue
            not_joined.append(idx)
        except requests.exceptions.Timeout:
            not_joined.append(idx)
        except Exception as e:
            print(f"[-] Channel check error {username}: {e}")
            not_joined.append(idx)
    
    return len(not_joined) == 0, not_joined

# ─── ASYNC WRAPPER ─────────────────────────────────────────────────────────
async def check_user_channels(user_id):
    """Async wrapper for channel check - runs in executor to not block bot"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(executor, check_user_channels_sync, user_id)

# ─── INSTAGRAM RESET ENGINE ────────────────────────────────────────────────
def gen_dev(cp):
    aid = f"android-{''.join(random.choices(string.hexdigits.lower(),k=16))}"
    ua = f"Instagram 394.0.0.46.81 Android ({random.choice(['28/9','29/10','30/11','31/12'])}; {random.choice(['240dpi','320dpi','480dpi'])}; {random.choice(['720x1280','1080x1920','1440x2560'])}; {random.choice(['samsung','xiaomi','huawei','oneplus','google'])}; {random.choice(['SM-G975F','Mi-9T','P30-Pro','ONEPLUS-A6003','Pixel-4'])}; intel; en_US; {random.randint(100000000,999999999)})"
    wid = str(uuid.uuid4())
    pw = f'#PWD_INSTAGRAM:0:{int(datetime.now().timestamp())}:{cp}'
    return aid, ua, wid, pw

def mkh(mid="", ua=""):
    return {"Content-Type":"application/x-www-form-urlencoded; charset=UTF-8",
            "X-Bloks-Version-Id":"e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd",
            "X-Mid":mid,"User-Agent":ua,"Content-Length":"9481"}

def id_user(uid):
    try:
        r = requests.get(f"https://i.instagram.com/api/v1/users/{uid}/info/",
            headers={"User-Agent":"Instagram 219.0.0.12.117 Android","Accept":"application/json","X-IG-App-ID":"936619743392459"},timeout=5)
        if "<!DOCTYPE" in r.text: return "Private/Deleted"
        return r.json()["user"]["username"]
    except: return "Unknown"

def reset_pass(link, pw):
    """FAST Instagram reset - synchronous, no delays"""
    try:
        aid, ua, wid, PASSWORD = gen_dev(pw)
        uidb36 = link.split("uidb36=")[1].split("&token=")[0]
        token = link.split("&token=")[1].split(":")[0]
        
        # Step 1
        r = requests.post("https://i.instagram.com/api/v1/accounts/password_reset/",
            headers=mkh(ua=ua),
            data={"source":"one_click_login_email","uidb36":uidb36,"device_id":aid,"token":token,"waterfall_id":wid},
            timeout=15)
        
        if "user_id" not in r.text:
            if "challenge_required" in r.text: return {"success":False,"error":"Account has 2FA/security challenge."}
            if "expired" in r.text.lower(): return {"success":False,"error":"Reset link expired."}
            return {"success":False,"error":"Invalid reset link"}
        
        mid = r.headers.get("Ig-Set-X-Mid","")
        j = r.json()
        uid, cni = j["user_id"], j["cni"]
        nn = j.get("nonce_code","")
        cc = j.get("challenge_context","")
        
        # Step 2
        u2 = "https://i.instagram.com/api/v1/bloks/apps/com.instagram.challenge.navigation.take_challenge/"
        d2 = {"user_id":str(uid),"cni":str(cni),"nonce_code":str(nn),
              "bk_client_context":'{"bloks_version":"e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd","styles_id":"instagram"}',
              "challenge_context":str(cc),
              "bloks_versioning_id":"e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd","get_challenge":"true"}
        r2 = requests.post(u2, headers=mkh(mid,ua), data=d2, timeout=15).text.replace('\\','')
        
        try: ccf = r2.split(f'(bk.action.i64.Const, {cni}), "')[1].split('", (bk.action.bool.Const, false)))')[0]
        except: return {"success":False,"error":"Challenge extraction failed"}
        
        # Step 3
        d3 = {"is_caa":"False","source":"","uidb36":uidb36,
              "error_state":json.dumps({"type_name":"str","index":0,"state_id":1048583541}),
              "afv":"","cni":str(cni),"token":token,"has_follow_up_screens":"0",
              "bk_client_context":json.dumps({"bloks_version":"e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd","styles_id":"instagram"}),
              "challenge_context":ccf,
              "bloks_versioning_id":"e061cacfa956f06869fc2b678270bef1583d2480bf51f508321e64cfb5cc12bd",
              "enc_new_password1":PASSWORD,"enc_new_password2":PASSWORD}
        requests.post(u2, headers=mkh(mid,ua), data=d3, timeout=15)
        
        uname = id_user(uid)
        return {"success":True,"password":pw,"user_id":uid,"username":uname}
    except: return {"success":False,"error":"Connection error or rate limited"}
    # ═══════════════════════════════════════════════════════════════════════════
# PART 2 - TELEGRAM BOT
# ═══════════════════════════════════════════════════════════════════════════

client = TelegramClient(StringSession(), API_ID, API_HASH).start(bot_token=BOT_TOKEN)
print(f"{G}[+] VORTEX v3.0 FAST + PRIVATE CHANNEL SUPPORT{N}")

def mk_btns(nj):
    btns = []
    for idx in nj:
        cd = CHANNELS.get(idx,{})
        lbl = "🔒" if cd.get("type")=="private" else "📢"
        link = cd.get("invite_link") or cd.get("link","")
        btns.append([Button.url(f"{lbl} Channel {idx}", link)])
    if btns: btns.append([Button.inline("✅ Joined All", b"joined")])
    return btns

# ─── /START ────────────────────────────────────────────────────────────────
@client.on(events.NewMessage(pattern="/start"))
async def start_cmd(event):
    s = await event.get_sender()
    uid = s.id
    all_joined, nj = await check_user_channels(uid)
    
    if all_joined:
        user_state[uid] = {"step":"link"}
        await event.respond(
            "**🔐 VORTEX PREMIUM v3.0**\n\n"
            "✅ **ACCESS GRANTED**\n\n"
            "📌 **STEPS:**\n"
            "1️⃣ Send Instagram Reset Link\n"
            "2️⃣ Send New Password\n"
            "3️⃣ Done ✅\n\n"
            "**📤 Send reset link:**"
        )
    else:
        msg = "⚠️ **VERIFICATION REQUIRED**\n\n"
        for idx in nj:
            cd = CHANNELS.get(idx,{})
            typ = cd.get("type","public")
            if typ == "private":
                msg += f"🔒 **Channel {idx}:** {cd.get('username','')} (Request to Join)\n"
            else:
                msg += f"❌ **Channel {idx}:** {cd.get('username','')}\n"
        
        if any(CHANNELS.get(i,{}).get("type")=="private" for i in nj):
            msg += "\n🔒 **Private Channel:** Click link → Tap 'Request to Join' → Wait for approval"
        msg += "\n\nThen tap **✅ Joined All**"
        await event.respond(msg, buttons=mk_btns(nj))

# ─── JOINED CALLBACK ───────────────────────────────────────────────────────
@client.on(events.CallbackQuery(data=b"joined"))
async def joined_cb(event):
    s = await event.get_sender()
    uid = s.id
    all_joined, nj = await check_user_channels(uid)
    
    if all_joined:
        user_state[uid] = {"step":"link"}
        await event.edit("**✅ VERIFIED!**\n\n**📤 Send Instagram reset link:**")
    else:
        msg = "❌ **NOT VERIFIED**\n\n"
        for idx in nj:
            cd = CHANNELS.get(idx,{})
            typ = cd.get("type","public")
            if typ == "private":
                msg += f"🔒 **Channel {idx}:** {cd.get('username','')} (Pending approval)\n"
            else:
                msg += f"❌ **Channel {idx}:** {cd.get('username','')}\n"
        msg += "\n📌 **Still not joined?**\n"
        msg += "• Make sure you **joined** (not just opened the link)\n"
        msg += "• For private: Admin must **approve** your join request\n"
        msg += "• Then tap button again\n\n"
        msg += "👉 Tap **✅ Joined All** to re-check"
        await event.edit(msg, buttons=mk_btns(nj))

# ─── ADMIN: ADD CHANNEL ────────────────────────────────────────────────────
@client.on(events.NewMessage(pattern="/addchannel"))
async def add_ch(event):
    s = await event.get_sender()
    if s.id not in ADMIN_IDS: return await event.respond("**⛔ UNAUTHORIZED**")
    
    parts = event.message.text.strip().split(maxsplit=3)
    if len(parts) < 3:
        return await event.respond(
            "**Usage:**\n\n"
            "**Public:** `/addchannel <invite_link> <@username>`\n"
            "**Private:** `/addchannel <invite_link> <@username> private`\n\n"
            "Example: `/addchannel https://t.me/+abc123 @my_private_channel private`"
        )
    
    link = parts[1]
    uname = "@" + parts[2].lstrip("@")
    typ = "private" if (len(parts) > 3 and parts[3].lower() == "private") else "public"
    nxt = max(CHANNELS.keys()) + 1 if CHANNELS else 1
    
    CHANNELS[nxt] = {
        "type": typ,
        "link": link,
        "username": uname,
        "invite_link": link
    }
    save_channels()
    
    await event.respond(
        f"**✅ Channel {nxt} Added** ({typ})\n"
        f"Username: {uname}\n"
        f"Link: {link}\n\n"
        f"{'🔒 Make sure bot is ADMIN in the private channel!' if typ=='private' else '📢 Bot must be admin in the channel!'}"
    )

# ─── ADMIN: REMOVE CHANNEL ────────────────────────────────────────────────
@client.on(events.NewMessage(pattern="/rmchannel"))
async def rm_ch(event):
    s = await event.get_sender()
    if s.id not in ADMIN_IDS: return await event.respond("**⛔ UNAUTHORIZED**")
    parts = event.message.text.strip().split()
    if len(parts) < 2:
        cl = "\n".join([f"  {k}: {v['username']} ({v.get('type','public')})" for k,v in CHANNELS.items()])
        return await event.respond(f"Usage: `/rmchannel <n>`\n\n**Current:**\n{cl}")
    try:
        idx = int(parts[1])
        if idx not in CHANNELS: return await event.respond(f"**❌ Channel {idx} not found**")
        rem = CHANNELS.pop(idx); save_channels()
        await event.respond(f"**✅ Removed Ch {idx}:** {rem['username']}")
    except: await event.respond("**❌ Invalid number**")

# ─── ADMIN: LIST CHANNELS ──────────────────────────────────────────────────
@client.on(events.NewMessage(pattern="/channels"))
async def list_ch(event):
    s = await event.get_sender()
    if s.id not in ADMIN_IDS: return await event.respond("**⛔ UNAUTHORIZED**")
    if not CHANNELS: return await event.respond("No channels. Use `/addchannel`")
    msg = "**📢 CHANNELS**\n\n"
    for idx,cd in sorted(CHANNELS.items()):
        ic = "🔒" if cd.get("type")=="private" else "📢"
        msg += f"{ic} **{idx}:** {cd['username']} ({cd.get('type','public')})\n   {cd['link']}\n\n"
    await event.respond(msg)

# ─── LEGACY /SET ───────────────────────────────────────────────────────────
@client.on(events.NewMessage(pattern="/set"))
async def set_ch(event):
    s = await event.get_sender()
    if s.id not in ADMIN_IDS: return await event.respond("**⛔ UNAUTHORIZED**")
    cmd = event.message.text.strip().split()[0].lower()
    mp = {"/set":1,"/set2":2,"/set3":3}
    idx = mp.get(cmd,0)
    if not idx: return
    parts = event.message.text.strip().split(maxsplit=2)
    if len(parts) < 3: return await event.respond(f"Usage: `{cmd} <link> <@username>`")
    CHANNELS[idx] = {"type":"public","link":parts[1],"username":"@"+parts[2].lstrip("@"),"invite_link":parts[1]}
    save_channels()
    await event.respond(f"**✅ Channel {idx} Updated**\n{CHANNELS[idx]['username']}")
    # ═══════════════════════════════════════════════════════════════════════════
# PART 3 - MESSAGE HANDLER + MAIN
# ═══════════════════════════════════════════════════════════════════════════

@client.on(events.NewMessage)
async def msg_handler(event):
    if event.message.text.startswith("/"): return
    s = await event.get_sender()
    uid = s.id
    txt = event.message.text.strip()
    
    # FAST channel check - sync call in executor
    all_joined, nj = await check_user_channels(uid)
    if not all_joined:
        msg = "⚠️ **VERIFY FIRST**\n\n"
        for idx in nj:
            cd = CHANNELS.get(idx,{})
            typ = cd.get("type","public")
            if typ == "private": msg += f"🔒 **Ch {idx}:** {cd.get('username','')} (Request to Join)\n"
            else: msg += f"❌ **Ch {idx}:** {cd.get('username','')}\n"
        msg += "\nTap **✅ Joined All** when done"
        return await event.respond(msg, buttons=mk_btns(nj))
    
    if uid not in user_state: user_state[uid] = {"step":"link"}
    st = user_state[uid]
    
    if st["step"] == "link":
        if "uidb36=" not in txt:
            return await event.respond("**❌ Invalid!** Send Valid link with ")
        user_state[uid] = {"step":"pass","link":txt}
        await event.respond("**✅ Link saved!**\n\n**🔑 Now send new password** (min 6 chars):")
    
    elif st["step"] == "pass":
        if len(txt) < 6:
            return await event.respond("**❌ Min 6 chars:**")
        
        user_state[uid] = {"step":"busy"}
        msg = await event.respond("**🔄 Resetting the password wait...**")
        
        try:
            # Run reset in executor - bot stays responsive
            loop = asyncio.get_event_loop()
            res = await loop.run_in_executor(executor, reset_pass, st["link"], txt)
            
            if res.get("success"):
                await msg.edit(
                    "━━━━━━━━━━━━━━━━━\n"
                    "**✅ PASSWORD RESET SUCCESSFUL**\n"
                    "━━━━━━━━━━━━━━━━━\n\n"
                    f"**👤 Username:** `{res['username']}`\n"
                    f"**🔑 New Password:** `{res['password']}`\n\n"
                    "━━━━━━━━━━━━━━━━━\n"
                    "**⚡ VORTEX PREMIUM v3.0**\n"
                    "By @dochains \n\n"
                    "Send Another Valid Reset Link"
                )
            else:
                await msg.edit(
                    "━━━━━━━━━━━━━━━━━\n"
                    "**❌ RESET FAILED**\n"
                    "━━━━━━━━━━━━━━━━━\n\n"
                    f"**Error:** `{res.get('error')}`\n\n"
                    "Send `/start` to retry"
                )
        except Exception as ex:
            await msg.edit(f"**❌ Error:** `{str(ex)}`\n\nSend `/start`")
        
        user_state[uid] = {"step":"link"}


# ─── CHAT ACTION HANDLER (Private channel join request detect) ─────────────
@client.on(events.ChatAction)
async def chat_action(event):
    """Detect user joins or sends join request to managed channels"""
    try:
        # user_joined = user was added via invite link
        # user_added = user was added by another admin
        if event.user_joined or event.user_added:
            uid = event.user_id
            chat = await event.get_chat()
            ch_username = chat.username if hasattr(chat,'username') else ""
            
            for idx, cd in CHANNELS.items():
                stored_user = cd.get("username","").lstrip("@")
                # Match by username OR by chat ID
                if (stored_user and stored_user.lower() == ch_username.lower()) or str(chat.id) in str(stored_user):
                    print(f"{G}[+] User {uid} joined channel {idx} ({cd.get('username','')}){N}")
                    break
    except:
        pass


# ─── MAIN ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"{G}[+] VORTEX PREMIUM v3.0 - FAST + PRIVATE CHANNEL{N}")
    print(f"{G}[+] {len(CHANNELS)} channels{N}")
    for idx,cd in sorted(CHANNELS.items()):
        print(f"    Ch {idx}: {cd['username']} ({cd.get('type','public')})")
    print(f"{G}[+] Bot Running (FAST MODE){N}")
    print(f"{G}[+] Bot MUST be ADMIN in ALL channels!{N}")
    print(f"{G}[+] Private channels: Bot must be admin to verify join requests{N}")
    
    try:
        client.run_until_disconnected()
    except KeyboardInterrupt:
        print(f"\n{Z}[-] Stopped{N}")
    except Exception as e:
        print(f"\n{Z}[-] Error: {e}{N}")
