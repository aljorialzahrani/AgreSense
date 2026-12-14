import time
import smbus
import board
import adafruit_dht
import RPi.GPIO as GPIO
from telegram import Update
from telegram.ext import Updater, CommandHandler, CallbackContext

# === CONFIGURATION ===
BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
PUMP_PIN = 22
DHT_PIN = 27
THRESHOLD_SOIL_PERCENT = 30
LDR_WARN_PERCENT = 80
TEMP_WARN_C = 35
WATER_EMPTY_THRESHOLD = 20

# === PCF8591 Channels ===
SOIL_CHANNEL = 0
WATER_CHANNEL = 2
LDR_CHANNEL = 3

# === INITIALIZE ===
bus = smbus.SMBus(1)
address = 0x48
dht_sensor = adafruit_dht.DHT22(getattr(board, f"D{DHT_PIN}"))

GPIO.setmode(GPIO.BCM)
GPIO.setup(PUMP_PIN, GPIO.OUT)
GPIO.output(PUMP_PIN, GPIO.HIGH)  # Pump OFF initially (active LOW relay)

# === WARNING FLAGS (to send one message per event) ===
warnings = {"soil": False, "ldr": False, "water": False, "temp": False}
CHAT_ID = None  # Will be set with /link

def send_once(bot, key, message):
    global warnings, CHAT_ID
    if not warnings[key] and CHAT_ID:
        bot.send_message(chat_id=CHAT_ID, text=message)
        warnings[key] = True

def reset_warning(key):
    warnings[key] = False

# === SENSOR READING & CALIBRATION ===
def read_analog(channel):
    bus.write_byte(address, 0x40 | channel)
    bus.read_byte(address)
    return bus.read_byte(address)

def moving_average(channel, count=10):
    readings = [read_analog(channel) for _ in range(count)]
    return sum(readings) / count

def calibrate_soil(raw):
    return max(0, min(100, round(((180 - raw) / (180 - 70)) * 100, 1)))

def calibrate_ldr(raw):
    return max(0, min(100, round(((raw - 50) / (130 - 50)) * 100, 1)))

def get_status():
    soil_avg = moving_average(SOIL_CHANNEL)
    ldr_avg = moving_average(LDR_CHANNEL)
    water_avg = moving_average(WATER_CHANNEL)

    try:
        temp = dht_sensor.temperature
    except Exception:
        temp = 0

    soil_percent = calibrate_soil(soil_avg)
    light_percent = calibrate_ldr(ldr_avg)
    water_status = "Empty" if water_avg < WATER_EMPTY_THRESHOLD else "Available"

    return {
        "soil": soil_percent,
        "light": light_percent,
        "water": water_status,
        "temp": temp,
    }

# === TELEGRAM COMMAND HANDLERS ===
def start(update: Update, context: CallbackContext):
    update.message.reply_text("Welcome! Use /link to receive alerts and /status for the latest readings.")

def link(update: Update, context: CallbackContext):
    global CHAT_ID
    CHAT_ID = update.message.chat_id
    update.message.reply_text("Bot is now linked to this chat for alerts.")

def status(update: Update, context: CallbackContext):
    data = get_status()
    msg = (
        f"*Current Farm Status*\n"
        f"- Soil Moisture: {data['soil']}%\n"
        f"- Light Intensity: {data['light']}%\n"
        f"- Water Tank: {data['water']}\n"
        f"- Temperature: {data['temp']:.1f}°C"
    )
    update.message.reply_text(msg, parse_mode="Markdown")

# === AUTOMATION LOOP ===
def automation_loop(bot):
    while True:
        data = get_status()
        print(f"Soil: {data['soil']}%, Light: {data['light']}%, Temp: {data['temp']}°C, Water: {data['water']}")

        # Pump automation
        if data["soil"] <= THRESHOLD_SOIL_PERCENT:
            GPIO.output(PUMP_PIN, GPIO.LOW)
            send_once(bot, "soil", "⚠️ Soil is dry (<30%). Pump activated!")
        else:
            GPIO.output(PUMP_PIN, GPIO.HIGH)
            reset_warning("soil")

        # Light warning
        if data["light"] >= LDR_WARN_PERCENT:
            send_once(bot, "ldr", "☀️ Warning: Light intensity is too high (≥80%)!")
        else:
            reset_warning("ldr")

        # Water level warning
        if data["water"] == "Empty":
            send_once(bot, "water", "🚰 Water tank is empty! Please refill.")
        else:
            reset_warning("water")

        # Temperature warning
        if data["temp"] and data["temp"] >= TEMP_WARN_C:
            send_once(bot, "temp", "🌡️ Warning: Temperature is too high (>35°C)!")
        else:
            reset_warning("temp")

        time.sleep(10)

# === MAIN ENTRY POINT ===
def main():
    updater = Updater(BOT_TOKEN, use_context=True)
    dp = updater.dispatcher
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("status", status))
    dp.add_handler(CommandHandler("link", link))
    updater.start_polling()

    # Wait for /link before sending any automated alerts
    global CHAT_ID
    while CHAT_ID is None:
        time.sleep(1)

    automation_loop(updater.bot)

if __name__ == "__main__":
    main()
