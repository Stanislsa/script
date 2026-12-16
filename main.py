"""
Daily Advent Calendar Message Automation
Generates personalized messages via Google Gemini and sends them to Advent with Friends calendar.
"""
import os
import json
import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo
from playwright.async_api import async_playwright
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Configuration from environment variables
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SENDER_NAME = os.getenv("SENDER_NAME", "Ami secret")
CALENDAR_URL = os.getenv("CALENDAR_URL", "https://adventwithfriends.cool/c/68sbacek")
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"
ALLOW_MULTI_MESSAGE = os.getenv("ALLOW_MULTI_MESSAGE", "false").lower() == "true"
MESSAGE_SLOT = os.getenv("MESSAGE_SLOT", "morning").lower()

HISTORY_FILE = "messages_history.json"
MAX_MESSAGE_LENGTH = 250
MORNING_ANNOUNCEMENT = (
    "On se retrouve à 16 h 30 (heure de Madagascar) pour ton deuxième "
    "message, spécial motivation du soir !"
)


def load_history():
    """Load message history from JSON file."""
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_history(history):
    """Save message history to JSON file."""
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def is_evening_announcement_day(now=None):
    """Return whether the calendar has a scheduled evening message today."""
    now = now or datetime.now(ZoneInfo("Indian/Antananarivo"))
    return now.month == 12 and 1 <= now.day <= 25


def format_message(message, message_slot, include_evening_announcement=False):
    """Apply the message length limit and include the evening time in morning messages."""
    message = message.strip().strip('"\'').strip()

    if message_slot == "morning":
        if not include_evening_announcement:
            return message[:MAX_MESSAGE_LENGTH].rstrip()

        available_length = MAX_MESSAGE_LENGTH - len(MORNING_ANNOUNCEMENT) - 1
        message = message[:available_length].rstrip()
        return f"{message} {MORNING_ANNOUNCEMENT}" if message else MORNING_ANNOUNCEMENT

    if message_slot == "evening":
        return message[:MAX_MESSAGE_LENGTH].rstrip()

    raise ValueError(f"Unsupported MESSAGE_SLOT: {message_slot}")


def generate_message(history, message_slot, include_evening_announcement=False):
    """
    Generate a personalized message for Khezia using Google Gemini.
    Messages stay below 250 characters to respect the site's 280-character limit.
    """
    client = genai.Client(api_key=GEMINI_API_KEY)

    # Build context from history to avoid repetition
    previous_messages = "\n".join([f"- {msg['text']}" for msg in history[-10:]])

    if message_slot == "morning":
        morning_limit = MAX_MESSAGE_LENGTH
        reminder = ""
        if include_evening_announcement:
            morning_limit -= len(MORNING_ANNOUNCEMENT) + 1
            reminder = "Le rappel de son deuxième message sera ajouté automatiquement."
        prompt = f"""Écris un petit mot spontané, chaleureux et un peu drôle pour Khezia, à glisser dans un calendrier de l'Avent.
Fais-lui commencer la journée avec le sourire. {reminder}

Contraintes :
- Maximum {morning_limit} caractères.
- Français fluide, naturel et bien écrit.
- Évite les clichés lourdement « IA » ou les blagues tirées par les cheveux.
- Pas de guillemets, d'introduction ni de conclusion.
- Fais un message différent de ceux-ci :
{previous_messages}

Donne uniquement le message, rien d'autre."""
        fallback = "Joyeux décembre Khezia ! 🎄✨"
    elif message_slot == "evening":
        prompt = f"""Écris un petit message de motivation du soir pour Khezia.
Encourage-la chaleureusement à poursuivre sa journée et à être fière de ses efforts, avec un ton naturel et jamais forcé.

Contraintes :
- Maximum {MAX_MESSAGE_LENGTH} caractères.
- Français fluide, naturel et bien écrit.
- Évite les clichés lourdement « IA ».
- Pas de guillemets, d'introduction ni de conclusion.
- Fais un message différent de ceux-ci :
{previous_messages}

Donne uniquement le message, rien d'autre."""
        fallback = "La journée n'est pas finie : un petit pas de plus, et tu peux être fière de toi ! 💪"
    else:
        raise ValueError(f"Unsupported MESSAGE_SLOT: {message_slot}")

    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=types.Content(
                parts=[types.Part(text=prompt)],
            ),
        )
        message = (response.text or "").strip() or fallback
    except Exception as e:
        print(f"Error generating message: {e}")
        message = fallback

    return format_message(message, message_slot, include_evening_announcement)


async def fill_calendar(message, sender_name):
    """
    Navigate to Advent with Friends and fill an available calendar box.
    If ALLOW_MULTI_MESSAGE is true, can also add to already filled boxes.
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)
        page = await browser.new_page()
        
        try:
            print(f"Navigating to {CALENDAR_URL}")
            await page.goto(CALENDAR_URL, wait_until="networkidle")
            
            # Look for available boxes
            print("Looking for available boxes...")
            empty_boxes = await page.query_selector_all('.door.empty')
            filled_boxes = await page.query_selector_all('.door.filled')
            
            target_box = None
            is_filled = False
            
            if ALLOW_MULTI_MESSAGE:
                # In multi-message mode, prefer empty boxes but can use filled ones
                all_boxes = empty_boxes + filled_boxes
                if not all_boxes:
                    print("No boxes available (empty or filled). Calendar might be full.")
                    await browser.close()
                    return False
                
                target_box = all_boxes[0]
                is_filled = target_box in filled_boxes
                
                if is_filled:
                    print(f"Multi-message mode: Using filled box (will add another message)")
                else:
                    print(f"Found {len(empty_boxes)} empty boxes")
            else:
                # Standard mode: only empty boxes
                if not empty_boxes:
                    print("No empty boxes available. Calendar might be full.")
                    await browser.close()
                    return False
                
                print(f"Found {len(empty_boxes)} empty boxes")
                target_box = empty_boxes[0]
            
            # Click on the target box
            box_text = await target_box.inner_text()
            print(f"Clicking on box: {box_text[:50]}")
            await target_box.click()
            
            # Wait for form to appear
            await page.wait_for_timeout(2000)
            
            # If it's a filled box, handle the multi-message modal
            if is_filled:
                print("Filled box clicked - waiting for multi-message modal...")
                try:
                    # Wait for the modal to appear
                    add_btn = await page.wait_for_selector('#mu-add', timeout=5000)
                    print("Multi-message modal found - clicking 'Add my gift'")
                    await add_btn.click()
                    await page.wait_for_timeout(2000)
                except:
                    print("No multi-message modal appeared - might not support multi-message for this box")
                    await browser.close()
                    return False
            
            # Fill the message textarea
            print("Filling message...")
            textarea = await page.wait_for_selector('#f-text', timeout=10000)
            await textarea.fill(message)
            
            # Fill sender name
            print(f"Filling sender name: {sender_name}")
            name_input = await page.wait_for_selector('#f-from', timeout=10000)
            await name_input.fill(sender_name)
            
            # Take screenshot in dry run mode
            if DRY_RUN:
                print("DRY RUN: Taking screenshot and stopping before submission")
                await page.screenshot(path="debug_preview.png", full_page=True)
                print("Screenshot saved to debug_preview.png")
                await browser.close()
                return True
            
            # Click submit button
            print("Submitting message...")
            submit_btn = await page.wait_for_selector('.btn.big', timeout=10000)
            await submit_btn.click()
            
            # Wait for confirmation
            await page.wait_for_timeout(3000)
            
            print("Message submitted successfully!")
            await browser.close()
            return True
            
        except Exception as e:
            print(f"Error during automation: {e}")
            if not DRY_RUN:
                await page.screenshot(path="error_screenshot.png", full_page=True)
                print("Error screenshot saved to error_screenshot.png")
            await browser.close()
            return False


async def main():
    """Main execution function."""
    print("=" * 50)
    print("Advent Calendar Daily Message Automation")
    print("=" * 50)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Calendar URL: {CALENDAR_URL}")
    print(f"Sender: {SENDER_NAME}")
    print(f"DRY_RUN: {DRY_RUN}")
    print(f"HEADLESS: {HEADLESS}")
    print(f"ALLOW_MULTI_MESSAGE: {ALLOW_MULTI_MESSAGE}")
    print(f"MESSAGE_SLOT: {MESSAGE_SLOT}")
    print("=" * 50)
    
    if MESSAGE_SLOT not in {"morning", "evening"}:
        print(f"ERROR: Unsupported MESSAGE_SLOT: {MESSAGE_SLOT}")
        return

    # Validate API key
    if not GEMINI_API_KEY:
        print("ERROR: GEMINI_API_KEY environment variable not set")
        return
    
    local_now = datetime.now(ZoneInfo("Indian/Antananarivo"))
    include_evening_announcement = (
        MESSAGE_SLOT == "morning"
        and is_evening_announcement_day(local_now)
    )

    # Load history
    history = load_history()
    print(f"Loaded {len(history)} previous messages from history")
    
    # Generate message
    print(f"Generating {MESSAGE_SLOT} message with Gemini...")
    message = generate_message(history, MESSAGE_SLOT, include_evening_announcement)
    print(f"Generated message: {message}")
    print(f"Message length: {len(message)} characters")

    # Fill calendar
    success = await fill_calendar(message, SENDER_NAME)
    
    if success:
        # Save to history
        history.append({
            "date": local_now.isoformat(),
            "text": message,
            "sender": SENDER_NAME,
            "slot": MESSAGE_SLOT
        })
        save_history(history)
        print("Message saved to history")
    else:
        print("Failed to send message")
    
    print("=" * 50)
    print("Automation complete")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
