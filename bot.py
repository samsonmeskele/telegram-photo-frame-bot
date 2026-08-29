"""
Telegram Photo Frame Bot

Lets users pick a decorative frame and sends back their photo composited
into it. Handles aspect-ratio-aware cropping so the user's photo isn't
stretched or distorted to fit the frame.
"""

import logging
import os
from io import BytesIO

from dotenv import load_dotenv
from PIL import Image
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)

load_dotenv()

# --- CONFIGURATION ---
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

FRAMES_DIR = os.path.join(os.path.dirname(__file__), "frames")

# Maps a short id -> display name + filename inside FRAMES_DIR.
# Add your own frame PNGs (with transparency) to the frames/ folder and
# register them here.
AVAILABLE_FRAMES = {
    "1": {"file": "frame1.png", "name": "Classic Frame"},
    "2": {"file": "frame2.png", "name": "Modern Frame"},
    "3": {"file": "frame3.png", "name": "Holiday Frame"},
}

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)


# --- COMMAND HANDLERS ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Welcome message when user types /start"""
    user_first_name = update.message.from_user.first_name
    await update.message.reply_text(
        f"Hello {user_first_name}!\n\n"
        "I can add frames to your photos.\n"
        "Type /frame to see available frames and select one!"
    )


async def show_frames_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays previews of each frame and a button menu to select one."""

    await update.message.reply_text("Here are the available frames:")

    for key, data in AVAILABLE_FRAMES.items():
        frame_path = os.path.join(FRAMES_DIR, data["file"])
        if os.path.exists(frame_path):
            caption = f"Frame {key}: {data['name']}"
            with open(frame_path, "rb") as f:
                await update.message.reply_photo(photo=f, caption=caption)
        else:
            await update.message.reply_text(f"[Missing frame asset: {data['file']}]")

    keyboard = []
    row = []
    for key, data in AVAILABLE_FRAMES.items():
        button = InlineKeyboardButton(f"Select {key}", callback_data=f"select_{key}")
        row.append(button)
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "Click the button below to choose your frame:",
        reply_markup=reply_markup,
    )


async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles the frame-selection button click."""
    query = update.callback_query
    await query.answer()

    data = query.data  # e.g. "select_1"

    if data.startswith("select_"):
        frame_id = data.split("_")[1]

        if frame_id in AVAILABLE_FRAMES:
            context.user_data["selected_frame"] = frame_id
            frame_name = AVAILABLE_FRAMES[frame_id]["name"]
            await query.edit_message_text(
                text=f"You selected: *{frame_name}*.\n\nNow send me the photo you want to frame!",
                parse_mode="Markdown",
            )
        else:
            await query.edit_message_text(text="Error: that frame doesn't exist.")


def crop_image_to_aspect(image, target_aspect_ratio):
    """Crops an image to a target aspect ratio from the center."""
    img_width, img_height = image.size
    current_aspect = img_width / img_height

    if current_aspect > target_aspect_ratio:
        # Image is too wide -> crop the sides
        new_width = int(img_height * target_aspect_ratio)
        offset = (img_width - new_width) // 2
        box = (offset, 0, img_width - offset, img_height)
    else:
        # Image is too tall -> crop top/bottom
        new_height = int(img_width / target_aspect_ratio)
        offset = (img_height - new_height) // 2
        box = (0, offset, img_width, img_height - offset)

    return image.crop(box)


async def process_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Receives a photo, crops it to fit the selected frame, and overlays it."""

    selected_frame_id = context.user_data.get("selected_frame")
    if not selected_frame_id:
        await update.message.reply_text("You haven't selected a frame yet! Type /frame first.")
        return

    frame_info = AVAILABLE_FRAMES.get(selected_frame_id)
    frame_path = os.path.join(FRAMES_DIR, frame_info["file"]) if frame_info else None

    if not frame_info or not os.path.exists(frame_path):
        await update.message.reply_text("Error: frame file missing.")
        return

    await update.message.reply_text(f"Applying '{frame_info['name']}'...")

    photo_file = await update.message.photo[-1].get_file()
    photo_bytes = BytesIO()
    await photo_file.download_to_memory(photo_bytes)
    photo_bytes.seek(0)

    try:
        user_img = Image.open(photo_bytes).convert("RGBA")
        frame_img = Image.open(frame_path).convert("RGBA")

        frame_width, frame_height = frame_img.size
        frame_aspect = frame_width / frame_height

        user_img_cropped = crop_image_to_aspect(user_img, frame_aspect)
        user_img_final = user_img_cropped.resize((frame_width, frame_height), Image.Resampling.LANCZOS)

        # Composite the frame on top, using its own alpha as the mask
        user_img_final.paste(frame_img, (0, 0), frame_img)

        output_bytes = BytesIO()
        user_img_final = user_img_final.convert("RGB")
        user_img_final.save(output_bytes, format="JPEG", quality=95)
        output_bytes.seek(0)

        await update.message.reply_photo(
            photo=output_bytes,
            caption="Here is your framed photo! Type /frame to try another.",
        )

    except Exception as e:
        logging.error(f"Error processing image: {e}")
        await update.message.reply_text("Something went wrong processing the image.")


# --- MAIN EXECUTION ---
if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN is not set. Copy .env.example to .env and add your bot token."
        )

    application = ApplicationBuilder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("frame", show_frames_menu))
    application.add_handler(CallbackQueryHandler(button_click))
    application.add_handler(MessageHandler(filters.PHOTO, process_photo))

    print("Bot is running...")
    application.run_polling()
