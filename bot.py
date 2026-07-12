from telethon import TelegramClient, events
import asyncio
import json
import os
from datetime import datetime

# =============================================
# ========== بيانات الدخول (غيّرها إلزامياً) ==========
# =============================================
API_ID = 1234567          # ضع الـ API_ID الخاص بك من my.telegram.org
API_HASH = 'ضع_الهاش_هنا'  # ضع الـ API_HASH
BOT_TOKEN = 'ضع_التوكن_هنا' # ضع توكن البوت من @BotFather

# =============================================
# ========== إعدادات المجموعة ==========
# =============================================
CHAT_ID = -1001234567890   # ضع ID المجموعة (يبدأ بـ -100)
MAX_KICKS = 2              # عدد الطردات المسموح بها قبل التنزيل
ADMIN_IDS = []             # ضع هنا معرفات المشرفين المستثنيين (مثلاً: [123456, 789012])

# =============================================
# ========== ملف حفظ البيانات ==========
# =============================================
DATA_FILE = 'admin_data.json'

# تحميل البيانات المحفوظة سابقاً
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, 'r') as f:
        admin_kicks = json.load(f)
else:
    admin_kicks = {}

# =============================================
# ========== تشغيل العميل ==========
# =============================================
client = TelegramClient('bot_session', API_ID, API_HASH).start(bot_token=BOT_TOKEN)

# =============================================
# ========== حفظ البيانات دورياً ==========
# =============================================
async def save_data():
    while True:
        await asyncio.sleep(30)  # يحفظ كل 30 ثانية
        with open(DATA_FILE, 'w') as f:
            json.dump(admin_kicks, f)

# =============================================
# ========== مراقبة أحداث الطرد ==========
# =============================================
@client.on(events.ChatAction)
async def monitor_kicks(event):
    # التأكد أن الحدث في المجموعة المطلوبة
    if event.chat_id != CHAT_ID:
        return

    # التأكد أن الحدث هو طرد (وليس دخول أو مغادرة عادية)
    if not (event.user_left or event.kicked_by):
        return

    # معرف المشرف الذي قام بالطرد
    admin_id = event.kicked_by
    if admin_id is None:
        return

    # التحقق إذا كان المشرف مستثنى
    if admin_id in ADMIN_IDS:
        return

    # زيادة عداد الطرد لهذا المشرف
    admin_kicks[str(admin_id)] = admin_kicks.get(str(admin_id), 0) + 1

    # الحصول على اسم المشرف (للتبليغ)
    try:
        admin_entity = await client.get_entity(admin_id)
        admin_name = admin_entity.first_name or str(admin_id)
    except:
        admin_name = str(admin_id)

    # التحقق إذا تجاوز الحد المسموح
    if admin_kicks[str(admin_id)] >= MAX_KICKS:
        try:
            # تنزيل المشرف (سحب جميع الصلاحيات)
            await client.edit_admin(
                CHAT_ID,
                admin_id,
                is_admin=False,
                change_info=False,
                delete_messages=False,
                ban_users=False,
                invite_users=False,
                pin_messages=False,
                add_admins=False,
                manage_call=False,
                anonymous=False,
                manage_chat=False
            )

            # إرسال رسالة تنبيه للمجموعة
            await client.send_message(
                CHAT_ID,
                f"👿 **تم تنزيل المشرف تلقائياً**\n"
                f"👤 {admin_name}\n"
                f"📊 عدد الطردات: {MAX_KICKS}\n"
                f"⏰ الوقت: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"🔴 تم سحب جميع الصلاحيات منه"
            )

            # إعادة تعيين العداد لهذا المشرف
            admin_kicks[str(admin_id)] = 0

        except Exception as e:
            await client.send_message(
                CHAT_ID,
                f"⚠️ فشل تنزيل المشرف {admin_name}\n"
                f"السبب: {str(e)}"
            )

# =============================================
# ========== أمر عرض حالة المشرفين ==========
# =============================================
@client.on(events.NewMessage(pattern='/حالة'))
async def show_status(event):
    if event.chat_id != CHAT_ID:
        return

    if not admin_kicks:
        await event.reply("📊 **لا توجد طردات مسجلة حالياً**")
        return

    msg = "📊 **حالة المشرفين:**\n━━━━━━━━━━━━━━━━\n"
    for admin_id, count in admin_kicks.items():
        try:
            user = await client.get_entity(int(admin_id))
            name = user.first_name or f"مشرف {admin_id}"
        except:
            name = f"مشرف {admin_id}"
        msg += f"👤 {name}: {count} طرد\n"

    await event.reply(msg)

# =============================================
# ========== أمر إعادة ضبط العدادات ==========
# =============================================
@client.on(events.NewMessage(pattern='/إعادة_ضبط'))
async def reset_status(event):
    if event.chat_id != CHAT_ID:
        return

    # التحقق أن المرسل مشرف
    sender = await event.get_sender()
    permissions = await client.get_permissions(event.chat_id, sender)
    if not permissions.is_admin:
        await event.reply("❌ فقط المشرفين يمكنهم استخدام هذا الأمر")
        return

    admin_kicks.clear()
    await event.reply("✅ تم إعادة ضبط جميع العدادات بنجاح")

# =============================================
# ========== أمر إضافة مشرف للاستثناء ==========
# =============================================
@client.on(events.NewMessage(pattern='/استثناء (\\d+)'))
async def add_exception(event):
    if event.chat_id != CHAT_ID:
        return

    admin_id = int(event.pattern_match.group(1))
    if admin_id not in ADMIN_IDS:
        ADMIN_IDS.append(admin_id)
        await event.reply(f"✅ تم استثناء المشرف {admin_id} من نظام الحماية")
    else:
        await event.reply(f"⚠️ المشرف {admin_id} مستثنى بالفعل")

# =============================================
# ========== أمر إزالة استثناء ==========
# =============================================
@client.on(events.NewMessage(pattern='/الغاء_استثناء (\\d+)'))
async def remove_exception(event):
    if event.chat_id != CHAT_ID:
        return

    admin_id = int(event.pattern_match.group(1))
    if admin_id in ADMIN_IDS:
        ADMIN_IDS.remove(admin_id)
        await event.reply(f"✅ تم إلغاء استثناء المشرف {admin_id}")
    else:
        await event.reply(f"⚠️ المشرف {admin_id} غير مستثنى")

# =============================================
# ========== تشغيل البوت ==========
# =============================================
async def main():
    # بدء مهمة حفظ البيانات
    asyncio.create_task(save_data())

    print('✅ البوت شغال يا سيدي... أنتظر الأوامر 👺')
    print(f'📊 عدد المشرفين المسجلين: {len(admin_kicks)}')
    print(f'🛡️ عدد المشرفين المستثنيين: {len(ADMIN_IDS)}')

    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
