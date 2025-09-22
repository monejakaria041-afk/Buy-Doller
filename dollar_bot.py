# dollar_bot.py

import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Updater,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    Filters,
    CallbackContext,
)

# লগিং কনফিগার করা
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- কনফিগারেশন (এই অংশটি আপনার তথ্য দিয়ে পূরণ করুন) ---
BOT_TOKEN = "আপনার_টেলিগ্রাম_বট_টোকেন_এখানে_দিন"
ADMIN_GROUP_ID = -100123456789  # আপনার অ্যাডমিন গ্রুপের আইডি (মাইনাস চিহ্ন সহ)

# --- পেমেন্ট এবং রেট (এগুলো নিজের মতো পরিবর্তন করুন) ---
BUY_RATE = 125.0  # ব্যবহারকারী যখন ডলার কিনবে (আপনার সেলের রেট)
SELL_RATE = 120.0 # ব্যবহারকারী যখন ডলার সেল করবে (আপনার কেনার রেট)

BKASH_NUMBER = "01700000000"
NAGAD_NUMBER = "01800000000"
USDT_ADDRESS = "TRC20_USDT_ADDRESS_HERE" # আপনার USDT অ্যাড্রেস

# --- Conversation States ---
# ডলার কেনার জন্য
GET_BUY_AMOUNT, GET_BUY_PROOF = range(2)
# ডলার সেলের জন্য
GET_SELL_AMOUNT, GET_SELL_DETAILS, GET_SELL_PROOF = range(2, 5)


# --- বট হ্যান্ডলার ফাংশন ---

def start(update: Update, context: CallbackContext) -> None:
    """বট স্টার্ট করার কমান্ড"""
    keyboard = [
        [
            InlineKeyboardButton("✅ ডলার কিনুন (Buy USD)", callback_data='buy_usd'),
            InlineKeyboardButton("💰 ডলার সেল করুন (Sell USD)", callback_data='sell_usd')
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    update.message.reply_text(
        "👋 **স্বাগতম!**\n\nএটি একটি অটোমেটেড ডলার বাই-সেল প্ল্যাটফর্ম। অনুগ্রহ করে নিচের বাটন থেকে আপনার প্রয়োজন নির্বাচন করুন।",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

# --- ডলার কেনার সম্পূর্ণ প্রক্রিয়া ---

def start_buy(update: Update, context: CallbackContext) -> int:
    """ডলার কেনার প্রক্রিয়া শুরু করে"""
    query = update.callback_query
    query.answer()
    
    message = (
        f"**ডলার কেনার নিয়মাবলী:**\n\n"
        f"➡️ **রেট:** ১ ডলার = {BUY_RATE:.2f} টাকা।\n\n"
        f"**আমাদের পেমেন্ট নম্বর:**\n"
        f" বিকাশ (পার্সোনাল): `{BKASH_NUMBER}`\n"
        f" নগদ (পার্সোনাল): `{NAGAD_NUMBER}`\n\n"
        f"টাকা পাঠানোর পর ট্রানজেকশন আইডি এবং একটি স্ক্রিনশট জমা দিতে হবে।\n\n"
        f"**আপনি কত ডলার কিনতে চান?** অনুগ্রহ করে শুধু পরিমাণটি লিখুন (যেমন: 10)।"
    )
    query.edit_message_text(message, parse_mode='Markdown')
    return GET_BUY_AMOUNT

def get_buy_amount(update: Update, context: CallbackContext) -> int:
    """ব্যবহারকারীর কাছ থেকে ডলারের পরিমাণ গ্রহণ করে"""
    try:
        amount = float(update.message.text)
        if amount <= 0:
            update.message.reply_text("❌ পরিমাণটি অবশ্যই শূন্যের বেশি হতে হবে। আবার চেষ্টা করুন।")
            return GET_BUY_AMOUNT
            
        bdt_amount = amount * BUY_RATE
        context.user_data['buy_amount'] = amount
        context.user_data['bdt_amount'] = bdt_amount
        
        update.message.reply_text(
            f"✅ আপনাকে **{bdt_amount:.2f} টাকা** পেমেন্ট করতে হবে।\n\n"
            f"টাকা পাঠানোর পর **পেমেন্টের একটি স্ক্রিনশট পাঠান** এবং ছবির ক্যাপশনে আপনার **ট্রানজেকশন আইডি (TrxID)** লিখুন।"
        )
        return GET_BUY_PROOF
    except ValueError:
        update.message.reply_text("❌ অনুগ্রহ করে একটি সঠিক সংখ্যা লিখুন।")
        return GET_BUY_AMOUNT

def get_buy_proof(update: Update, context: CallbackContext) -> int:
    """পেমেন্টের প্রমাণ (স্ক্রিনশট) গ্রহণ করে"""
    user = update.effective_user
    photo = update.message.photo[-1]
    caption = update.message.caption or "N/A" # যদি ক্যাপশন না থাকে
    
    amount = context.user_data['buy_amount']
    bdt_amount = context.user_data['bdt_amount']

    admin_message = (
        f"🟢 **New Buy Order** 🟢\n\n"
        f"👤 **User:** @{user.username} (ID: `{user.id}`)\n"
        f"💵 **Wants to Buy:** {amount:.2f} USD\n"
        f"💳 **Should Pay:** {bdt_amount:.2f} BDT\n\n"
        f"📄 **Transaction ID:** {caption}\n\n"
        f"👇 **Payment Proof Below** 👇"
    )
    
    try:
        context.bot.send_message(chat_id=ADMIN_GROUP_ID, text=admin_message, parse_mode='Markdown')
        # ব্যবহারকারীর পাঠানো ছবিটি সরাসরি অ্যাডমিন গ্রুপে ফরোয়ার্ড করা
        context.bot.forward_message(chat_id=ADMIN_GROUP_ID, from_chat_id=user.id, message_id=update.message.message_id)
        
        update.message.reply_text("✅ আপনার অর্ডারটি সফলভাবে জমা হয়েছে। অ্যাডমিন খুব শীঘ্রই আপনার সাথে যোগাযোগ করে ডলার পাঠিয়ে দেবে।")
    except Exception as e:
        logger.error(f"Failed to process buy order: {e}")
        update.message.reply_text("❌ একটি সমস্যা হয়েছে। অনুগ্রহ করে কিছুক্ষণ পর আবার চেষ্টা করুন।")
        
    return ConversationHandler.END


# --- ডলার সেল করার সম্পূর্ণ প্রক্রিয়া ---

def start_sell(update: Update, context: CallbackContext) -> int:
    """ডলার সেল করার প্রক্রিয়া শুরু করে"""
    query = update.callback_query
    query.answer()
    
    message = (
        f"**ডলার সেল করার নিয়মাবলী:**\n\n"
        f"➡️ **রেট:** ১ ডলার = {SELL_RATE:.2f} টাকা।\n\n"
        f"**আমাদের USDT অ্যাড্রেস (TRC20):**\n`{USDT_ADDRESS}`\n\n"
        f"ডলার পাঠানোর পর ট্রানজেকশন আইডি এবং একটি স্ক্রিনশট জমা দিতে হবে।\n\n"
        f"**আপনি কত ডলার সেল করতে চান?** অনুগ্রহ করে শুধু পরিমাণটি লিখুন (যেমন: 10)।"
    )
    query.edit_message_text(message, parse_mode='Markdown')
    return GET_SELL_AMOUNT

def get_sell_amount(update: Update, context: CallbackContext) -> int:
    """সেল করার জন্য ডলারের পরিমাণ গ্রহণ করে"""
    try:
        amount = float(update.message.text)
        if amount <= 0:
            update.message.reply_text("❌ পরিমাণটি অবশ্যই শূন্যের বেশি হতে হবে। আবার চেষ্টা করুন।")
            return GET_SELL_AMOUNT
            
        bdt_amount = amount * SELL_RATE
        context.user_data['sell_amount'] = amount
        context.user_data['bdt_amount'] = bdt_amount
        
        update.message.reply_text(
            f"✅ আপনি **{bdt_amount:.2f} টাকা** পাবেন।\n\n"
            f"আপনি কোন নম্বরে টাকা নিতে চান? (যেমন: বিকাশ - 017...)"
        )
        return GET_SELL_DETAILS
    except ValueError:
        update.message.reply_text("❌ অনুগ্রহ করে একটি সঠিক সংখ্যা লিখুন।")
        return GET_SELL_AMOUNT

def get_sell_details(update: Update, context: CallbackContext) -> int:
    """টাকা নেওয়ার জন্য ব্যবহারকারীর পেমেন্ট নম্বর গ্রহণ করে"""
    context.user_data['payment_details'] = update.message.text
    update.message.reply_text(
        f"✅ ডলার পাঠানোর পর **লেনদেনের একটি স্ক্রিনশট পাঠান** এবং ছবির ক্যাপশনে আপনার **ট্রানজেকশন হ্যাশ (TxID)** লিখুন।"
    )
    return GET_SELL_PROOF

def get_sell_proof(update: Update, context: CallbackContext) -> int:
    """ডলার পাঠানোর প্রমাণ (স্ক্রিনশট) গ্রহণ করে"""
    user = update.effective_user
    caption = update.message.caption or "N/A"
    
    amount = context.user_data['sell_amount']
    bdt_amount = context.user_data['bdt_amount']
    payment_details = context.user_data['payment_details']

    admin_message = (
        f"🔴 **New Sell Order** 🔴\n\n"
        f"👤 **User:** @{user.username} (ID: `{user.id}`)\n"
        f"💵 **Wants to Sell:** {amount:.2f} USD\n"
        f"💳 **Should Receive:** {bdt_amount:.2f} BDT\n"
        f"📞 **Payment To:** {payment_details}\n\n"
        f"📄 **Transaction Hash:** {caption}\n\n"
        f"👇 **Transaction Proof Below** 👇"
    )
    
    try:
        context.bot.send_message(chat_id=ADMIN_GROUP_ID, text=admin_message, parse_mode='Markdown')
        context.bot.forward_message(chat_id=ADMIN_GROUP_ID, from_chat_id=user.id, message_id=update.message.message_id)
        
        update.message.reply_text("✅ আপনার সেল অর্ডারটি সফলভাবে জমা হয়েছে। অ্যাডমিন সবকিছু যাচাই করে খুব শীঘ্রই আপনাকে টাকা পাঠিয়ে দেবে।")
    except Exception as e:
        logger.error(f"Failed to process sell order: {e}")
        update.message.reply_text("❌ একটি সমস্যা হয়েছে। অনুগ্রহ করে কিছুক্ষণ পর আবার চেষ্টা করুন।")
        
    return ConversationHandler.END


def cancel(update: Update, context: CallbackContext) -> int:
    """যেকোনো সময় প্রক্রিয়া বাতিল করার জন্য"""
    update.message.reply_text('👍 প্রক্রিয়াটি বাতিল করা হয়েছে।')
    # ConversationHandler থেকে বের হয়ে যাওয়া
    return ConversationHandler.END

# --- প্রধান ফাংশন ---
def main() -> None:
    updater = Updater(BOT_TOKEN)
    dispatcher = updater.dispatcher

    # ডলার কেনার জন্য ConversationHandler
    buy_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_buy, pattern='^buy_usd$')],
        states={
            GET_BUY_AMOUNT: [MessageHandler(Filters.text & ~Filters.command, get_buy_amount)],
            GET_BUY_PROOF: [MessageHandler(Filters.photo, get_buy_proof)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )

    # ডলার সেল করার জন্য ConversationHandler
    sell_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_sell, pattern='^sell_usd$')],
        states={
            GET_SELL_AMOUNT: [MessageHandler(Filters.text & ~Filters.command, get_sell_amount)],
            GET_SELL_DETAILS: [MessageHandler(Filters.text & ~Filters.command, get_sell_details)],
            GET_SELL_PROOF: [MessageHandler(Filters.photo, get_sell_proof)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )

    dispatcher.add_handler(CommandHandler("start", start))
    dispatcher.add_handler(buy_conv_handler)
    dispatcher.add_handler(sell_conv_handler)

    updater.start_polling()
    logger.info("Dollar Buy/Sell Bot has started.")
    updater.idle()

if __name__ == '__main__':
    main()