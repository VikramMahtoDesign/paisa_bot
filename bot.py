import json
import os
import re
from datetime import datetime, date
from collections import defaultdict
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

# ── CONFIG ────────────────────────────────────────────────────────────────
BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")   # from @BotFather
DATA_FILE = os.environ.get("DATA_FILE", "/tmp/expenses.json")

# ── CATEGORIES ────────────────────────────────────────────────────────────
CATEGORY_RULES = {
    "Food":          ["zomato", "swiggy", "food", "lunch", "dinner", "breakfast", "chai", "tea",
                      "coffee", "restaurant", "eat", "hotel", "biryani", "pizza", "burger",
                      "snack", "canteen", "mess", "dabba", "tiffin"],
    "Transport":     ["uber", "ola", "petrol", "diesel", "fuel", "auto", "bus", "metro",
                      "rickshaw", "cab", "travel", "train", "flight", "rapido", "toll"],
    "Shopping":      ["amazon", "flipkart", "myntra", "meesho", "clothes", "shirt", "shoes",
                      "shopping", "purchase", "bought", "order", "delivery"],
    "Entertainment": ["netflix", "prime", "hotstar", "spotify", "youtube", "movie", "cinema",
                      "game", "concert", "party", "outing", "pubg", "steam"],
    "Health":        ["medicine", "doctor", "pharmacy", "hospital", "medical", "gym",
                      "fitness", "protein", "supplement", "health", "clinic", "apollo"],
    "Investments":   ["sip", "mutual fund", "stocks", "shares", "nse", "bse", "zerodha",
                      "groww", "invest", "fd", "ppf", "gold", "crypto", "savings"],
    "Utilities":     ["electricity", "water", "bill", "recharge", "mobile", "internet",
                      "wifi", "broadband", "gas", "cylinder", "maintenance"],
    "Rent":          ["rent", "pg", "hostel", "house", "flat", "room"],
    "Subscriptions": ["subscription", "annual", "membership", "plan", "premium", "pro"],
}

CATEGORY_ICONS = {
    "Food": "🍽️", "Transport": "🚗", "Shopping": "🛍️",
    "Entertainment": "🎬", "Health": "❤️", "Investments": "📈",
    "Utilities": "⚡", "Rent": "🏠", "Subscriptions": "🔁", "Others": "📦"
}

# ── DATA ──────────────────────────────────────────────────────────────────
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return []

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ── PARSER ────────────────────────────────────────────────────────────────
def extract_amount(text):
    """Extract amount from text. Handles: 500, 1.5k, 1500 rs, ₹500, 2.5k"""
    text = text.lower()
    # Handle k suffix: 1.5k, 2k, 1,500
    match = re.search(r'(?:rs\.?|₹|inr)?\s*(\d+(?:[.,]\d+)?)\s*k\b', text)
    if match:
        return int(float(match.group(1).replace(',', '')) * 1000)
    # Handle plain number with optional ₹/rs prefix or suffix
    match = re.search(r'(?:rs\.?|₹|inr)\s*(\d+(?:[,\d]*)?(?:\.\d+)?)', text)
    if match:
        return int(float(match.group(1).replace(',', '')))
    match = re.search(r'(\d+(?:[,\d]*)?(?:\.\d+)?)\s*(?:rs\.?|₹|inr|bucks?|rupees?)', text)
    if match:
        return int(float(match.group(1).replace(',', '')))
    # Plain number (last resort)
    match = re.search(r'\b(\d{2,6}(?:\.\d{1,2})?)\b', text)
    if match:
        return int(float(match.group(1).replace(',', '')))
    return None

def detect_category(text):
    text_lower = text.lower()
    for cat, keywords in CATEGORY_RULES.items():
        if any(kw in text_lower for kw in keywords):
            return cat
    return "Others"

def detect_type(text, category):
    if category == "Investments":
        return "investment"
    invest_words = ["invested", "invest", "sip", "mutual fund", "bought shares", "fd"]
    if any(w in text.lower() for w in invest_words):
        return "investment"
    return "expense"

def parse_message(text):
    amount = extract_amount(text)
    if not amount:
        return None
    category = detect_category(text)
    entry_type = detect_type(text, category)
    # Build short description: remove amount-related tokens, keep meaningful words
    desc = re.sub(r'(?:rs\.?|₹|inr|bucks?|rupees?)', '', text, flags=re.IGNORECASE)
    desc = re.sub(r'\b\d+(?:[.,]\d+)?\s*k?\b', '', desc)
    desc = re.sub(r'\b(paid|spent|pay|for|on|at|to|the|a|an|my|i|me)\b', '', desc, flags=re.IGNORECASE)
    desc = ' '.join(desc.split())[:40] or category
    return {
        "id": int(datetime.now().timestamp() * 1000),
        "amount": amount,
        "category": category,
        "type": entry_type,
        "description": desc.strip(),
        "raw": text,
        "date": date.today().isoformat()
    }

# ── HELPERS ───────────────────────────────────────────────────────────────
def fmt(n):
    return f"₹{n:,.0f}"

def this_month_entries(data):
    m = date.today().strftime("%Y-%m")
    return [e for e in data if e["date"].startswith(m)]

def spending_summary(entries):
    spend = sum(e["amount"] for e in entries if e["type"] == "expense")
    invest = sum(e["amount"] for e in entries if e["type"] == "investment")
    cats = defaultdict(int)
    for e in entries:
        if e["type"] == "expense":
            cats[e["category"]] += e["amount"]
    return spend, invest, cats

# ── COMMAND HANDLERS ──────────────────────────────────────────────────────
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    msg = (
        "👋 *Paisa Tracker* is live\\!\n\n"
        "Just message me anything:\n"
        "_\"Zomato 450\"_\n"
        "_\"Paid 1200 for petrol\"_\n"
        "_\"SIP 5000 done\"_\n\n"
        "*Commands:*\n"
        "/summary — this month overview\n"
        "/history — last 10 entries\n"
        "/insights — where to cut\n"
        "/delete — remove last entry\n"
        "/help — show this message"
    )
    await update.message.reply_text(msg, parse_mode="MarkdownV2")

async def summary(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    entries = this_month_entries(data)
    if not entries:
        await update.message.reply_text("No entries this month yet. Start tracking!")
        return
    spend, invest, cats = spending_summary(entries)
    month_label = date.today().strftime("%B %Y")
    lines = [f"📊 *{month_label}*\n"]
    lines.append(f"💸 Spent: *{fmt(spend)}*")
    lines.append(f"📈 Invested: *{fmt(invest)}*")
    lines.append(f"📝 Entries: {len(entries)}\n")
    if cats:
        lines.append("*By category:*")
        for cat, amt in sorted(cats.items(), key=lambda x: -x[1]):
            icon = CATEGORY_ICONS.get(cat, "📦")
            pct = int((amt / spend) * 100) if spend else 0
            bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
            lines.append(f"{icon} {cat}: {fmt(amt)} ({pct}%)\n`{bar}`")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def history(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data:
        await update.message.reply_text("No entries yet.")
        return
    recent = data[-10:][::-1]
    lines = ["📋 *Last 10 entries*\n"]
    for e in recent:
        icon = CATEGORY_ICONS.get(e["category"], "📦")
        sign = "+" if e["type"] == "investment" else "-"
        color = "📈" if e["type"] == "investment" else icon
        lines.append(f"{color} {fmt(e['amount'])} · {e['category']} · {e['date']}\n_{e['description']}_")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def insights(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    entries = this_month_entries(data)
    if not entries:
        await update.message.reply_text("No data this month to analyse.")
        return
    spend, invest, cats = spending_summary(entries)
    lines = ["🧠 *Spending Insights*\n"]
    if cats:
        top_cat, top_amt = max(cats.items(), key=lambda x: x[1])
        pct = int((top_amt / spend) * 100) if spend else 0
        lines.append(f"🚨 *Biggest leak:* {top_cat} at {fmt(top_amt)} ({pct}% of spend)")
    # Investment ratio
    total = spend + invest
    inv_pct = int((invest / total) * 100) if total else 0
    if inv_pct < 20:
        lines.append(f"⚠️ *Investment ratio:* Only {inv_pct}% — aim for 20%+")
    else:
        lines.append(f"✅ *Investment ratio:* {inv_pct}% — good discipline")
    # Daily average
    day_of_month = date.today().day
    daily_avg = spend / day_of_month
    lines.append(f"📅 *Daily avg spend:* {fmt(daily_avg)}")
    projected = daily_avg * 30
    lines.append(f"🔮 *Projected monthly:* {fmt(projected)}")
    # Cut suggestions
    lines.append("\n✂️ *Where to cut:*")
    if cats.get("Food", 0) > 5000:
        lines.append(f"• Food at {fmt(cats['Food'])} — meal prep 3 days/week saves ~₹1500")
    if cats.get("Entertainment", 0) > 2000:
        lines.append(f"• Entertainment at {fmt(cats['Entertainment'])} — review active subscriptions")
    if cats.get("Shopping", 0) > 3000:
        lines.append(f"• Shopping at {fmt(cats['Shopping'])} — 24hr rule before any purchase")
    if cats.get("Transport", 0) > 3000:
        lines.append(f"• Transport at {fmt(cats['Transport'])} — carpool or monthly pass?")
    if len(lines) < 6:
        lines.append("• Keep it up — spending looks under control this month")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def delete_last(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data:
        await update.message.reply_text("Nothing to delete.")
        return
    removed = data.pop()
    save_data(data)
    await update.message.reply_text(
        f"🗑 Removed: {fmt(removed['amount'])} · {removed['category']} · _{removed['description']}_",
        parse_mode="Markdown"
    )

async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    entry = parse_message(text)
    if not entry:
        await update.message.reply_text(
            "Couldn't find an amount. Try:\n_\"Zomato 450\"_ or _\"Paid 1200 for petrol\"_",
            parse_mode="Markdown"
        )
        return
    data = load_data()
    data.append(entry)
    save_data(data)
    icon = CATEGORY_ICONS.get(entry["category"], "📦")
    sign = "📈 Invested" if entry["type"] == "investment" else f"💸 Spent"
    reply = (
        f"{icon} *{sign} {fmt(entry['amount'])}*\n"
        f"Category: {entry['category']}\n"
        f"_{entry['description']}_\n\n"
        f"Use /summary to see this month's overview"
    )
    await update.message.reply_text(reply, parse_mode="Markdown")

# ── MAIN ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("🚀 Paisa Bot starting...")
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", start))
    app.add_handler(CommandHandler("summary", summary))
    app.add_handler(CommandHandler("history", history))
    app.add_handler(CommandHandler("insights", insights))
    app.add_handler(CommandHandler("delete", delete_last))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("✅ Bot is running. Open Telegram and message your bot!")
    app.run_polling()
