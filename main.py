"""
Daily Advent Calendar Message Automation
Generates personalized messages via Google Gemini and sends them to Advent with Friends calendar.
"""
import os
import json
import asyncio
import uuid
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

# Time window configuration
TIMEZONE = os.getenv("TIMEZONE", "Indian/Antananarivo")
MORNING_WINDOW_START = os.getenv("MORNING_WINDOW_START", "07:00")
MORNING_WINDOW_END = os.getenv("MORNING_WINDOW_END", "08:00")
EVENING_WINDOW_START = os.getenv("EVENING_WINDOW_START", "18:00")
EVENING_WINDOW_END = os.getenv("EVENING_WINDOW_END", "18:30")

HISTORY_FILE = "messages_history.json"
MAX_MESSAGE_LENGTH = 250


def parse_time(time_str):
    """Parse time string HH:MM to datetime.time object."""
    from datetime import time as dt_time
    hour, minute = map(int, time_str.split(':'))
    return dt_time(hour, minute)


def get_time_window(message_slot):
    """Get the time window for a given message slot."""
    if message_slot == "morning":
        return parse_time(MORNING_WINDOW_START), parse_time(MORNING_WINDOW_END)
    elif message_slot == "evening":
        return parse_time(EVENING_WINDOW_START), parse_time(EVENING_WINDOW_END)
    else:
        raise ValueError(f"Unsupported MESSAGE_SLOT: {message_slot}")


def is_within_time_window(now, message_slot):
    """Check if current time is within the configured time window."""
    from datetime import time as dt_time
    window_start, window_end = get_time_window(message_slot)
    current_time = now.time()
    return window_start <= current_time <= window_end


def is_past_time_window(now, message_slot):
    """Check if current time is past the configured time window."""
    from datetime import time as dt_time
    window_start, window_end = get_time_window(message_slot)
    current_time = now.time()
    return current_time > window_end


def get_time_window_str(message_slot):
    """Get the time window as a string for display."""
    if message_slot == "morning":
        return f"{MORNING_WINDOW_START}-{MORNING_WINDOW_END}"
    elif message_slot == "evening":
        return f"{EVENING_WINDOW_START}-{EVENING_WINDOW_END}"
    else:
        raise ValueError(f"Unsupported MESSAGE_SLOT: {message_slot}")


def generate_execution_id():
    """Generate a unique execution ID for this run."""
    return str(uuid.uuid4())


def has_message_for_slot_today(history, message_slot, now):
    """Check if a message has already been sent for this slot today."""
    today_str = now.strftime('%Y-%m-%d')
    for msg in history:
        msg_date = datetime.fromisoformat(msg.get('date', ''))
        if msg_date.strftime('%Y-%m-%d') == today_str and msg.get('slot') == message_slot:
            return True
    return False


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
    now = now or datetime.now(ZoneInfo(TIMEZONE))
    return now.month == 12 and 1 <= now.day <= 25


def format_message(message, message_slot, include_evening_announcement=False, evening_window_str=None):
    """Apply the message length limit and include the evening time in morning messages."""
    message = message.strip().strip('"\'').strip()

    if message_slot == "morning":
        if not include_evening_announcement:
            return message[:MAX_MESSAGE_LENGTH].rstrip()

        # Generate dynamic announcement with actual time window
        evening_window = evening_window_str or get_time_window_str("evening")
        announcement = f" On se retrouve ce soir entre {evening_window} pour ton deuxième message, spécial motivation !"
        available_length = MAX_MESSAGE_LENGTH - len(announcement) - 1
        message = message[:available_length].rstrip()
        return f"{message}{announcement}" if message else announcement

    if message_slot == "evening":
        return message[:MAX_MESSAGE_LENGTH].rstrip()

    raise ValueError(f"Unsupported MESSAGE_SLOT: {message_slot}")


def generate_message(history, message_slot, include_evening_announcement=False, evening_window_str=None):
    """
    Generate a personalized message for Khezia using Google Gemini.
    Messages stay below 250 characters to respect the site's 280-character limit.
    """
    client = genai.Client(api_key=GEMINI_API_KEY)

    # Build context from history to avoid repetition
    previous_messages = "\n".join([f"- {msg['text']}" for msg in history[-10:]])
    
    # Get current date for context
    local_now = datetime.now(ZoneInfo(TIMEZONE))
    date_str = local_now.strftime('%d %B')
    
    # Get evening window string
    evening_window = evening_window_str or get_time_window_str("evening")

    if message_slot == "morning":
        if include_evening_announcement:
            # Let Gemini generate the announcement naturally with the actual time window
            prompt = f"""Écris un petit mot pour Khezia comme si tu la connaissais bien et que tu lui laisses un message personnel dans un calendrier de l'Avent.

Contexte :
- Date : {date_str}
- Tu lui écris le matin
- Tu veux lui annoncer que tu lui enverras un deuxième message ce soir entre {evening_window}

Ton message doit :
- Être naturel, spontané et personnel
- Parfois être drôle, attentionné ou légèrement taquin
- Éviter les phrases trop parfaites et les expressions typiques de l'IA
- Annoncer naturellement le deuxième message du soir avec sa plage horaire ({evening_window})
- Faire comme si tu lui parlais vraiment
- Maximum 250 caractères TOTAL (annonce comprise)

Ne PAS utiliser :
- "Voici ton message"
- "Je suis content de t'écrire"
- Des phrases trop formelles
- Des citations génériques

Messages précédents (évite de répéter les mêmes formulations) :
{previous_messages}

Résultat UNIQUEMENT le message, rien d'autre."""
            fallback = f"Bonne journée Khezia ! On se retrouve ce soir entre {evening_window} pour un petit message de motivation."
        else:
            prompt = f"""Écris un petit mot pour Khezia comme si tu la connaissais bien et que tu lui laisses un message personnel dans un calendrier de l'Avent.

Contexte :
- Date : {date_str}
- Tu lui écris le matin

Ton message doit :
- Être naturel, spontané et personnel
- Parfois être drôle, attentionné ou légèrement taquin
- Éviter les phrases trop parfaites et les expressions typiques de l'IA
- Faire comme si tu lui parlais vraiment
- Maximum 250 caractères

Ne PAS utiliser :
- "Voici ton message"
- Des phrases trop formelles
- Des citations génériques

Messages précédents (évite de répéter les mêmes formulations) :
{previous_messages}

Résultat UNIQUEMENT le message, rien d'autre."""
            fallback = "Bonne journée Khezia !"
            
    elif message_slot == "evening":
        prompt = f"""Écris un petit message pour Khezia comme si tu la connaissais bien et que tu lui laisses un message personnel dans un calendrier de l'Avent.

Contexte :
- Date : {date_str}
- Tu lui écris le soir
- C'est ton deuxième message de la journée

Ton message doit :
- Être différent du message du matin
- Être naturel, chaleureux et encourageant
- Éviter les citations motivationnelles génériques
- Ne pas répéter systématiquement les mêmes encouragements
- Faire comme si tu lui parlais vraiment
- Maximum 250 caractères

Ne PAS utiliser :
- "Voici ton message"
- Des citations célèbres
- Des encouragements trop génériques comme "Tu peux le faire !"
- Annoncer un troisième message

Messages précédents (évite de répéter les mêmes formulations) :
{previous_messages}

Résultat UNIQUEMENT le message, rien d'autre."""
        fallback = "Courage pour la fin de journée, Khezia ! Sois fière de ce que tu as accompli aujourd'hui."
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

    # Don't add announcement here - Gemini already included it naturally
    return message[:MAX_MESSAGE_LENGTH].rstrip()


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
            
            # Wait for confirmation - check for success indicators
            await page.wait_for_timeout(2000)
            
            # Verify publication by checking for success indicators
            # Look for confirmation elements or check that the form is no longer visible
            try:
                # Check if we're redirected or if a success message appears
                # The site typically shows a success message or redirects
                await page.wait_for_timeout(1000)
                
                # Check if the form is still visible (if not, submission likely succeeded)
                form_visible = await page.query_selector('#f-text')
                if form_visible:
                    print("WARNING: Form still visible after submission - may have failed")
                    # Take screenshot for debugging
                    if not DRY_RUN:
                        await page.screenshot(path="submission_warning.png", full_page=True)
                        print("Screenshot saved to submission_warning.png")
                    await browser.close()
                    return False
                
                print("Message submitted successfully (form no longer visible)")
                await browser.close()
                return True
                
            except Exception as e:
                print(f"Error during confirmation check: {e}")
                if not DRY_RUN:
                    await page.screenshot(path="confirmation_error.png", full_page=True)
                    print("Screenshot saved to confirmation_error.png")
                await browser.close()
                return False
            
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
    
    local_now = datetime.now(ZoneInfo(TIMEZONE))
    execution_id = generate_execution_id()
    print(f"Time (local): {local_now.strftime('%Y-%m-%d %H:%M:%S')} ({TIMEZONE})")
    print(f"Execution ID: {execution_id}")
    print(f"Calendar URL: {CALENDAR_URL}")
    print(f"Sender: {SENDER_NAME}")
    print(f"DRY_RUN: {DRY_RUN}")
    print(f"HEADLESS: {HEADLESS}")
    print(f"ALLOW_MULTI_MESSAGE: {ALLOW_MULTI_MESSAGE}")
    print(f"MESSAGE_SLOT: {MESSAGE_SLOT}")
    print(f"Time window: {get_time_window_str(MESSAGE_SLOT)}")
    print("=" * 50)
    
    if MESSAGE_SLOT not in {"morning", "evening"}:
        print(f"ERROR: Unsupported MESSAGE_SLOT: {MESSAGE_SLOT}")
        return

    # Validate API key
    if not GEMINI_API_KEY:
        print("ERROR: GEMINI_API_KEY environment variable not set")
        return
    
    # Load history and check for duplicate
    history = load_history()
    print(f"Loaded {len(history)} previous messages from history")
    
    # Check if message already sent for this slot today
    if has_message_for_slot_today(history, MESSAGE_SLOT, local_now):
        print(f"WARNING: Message already sent for {MESSAGE_SLOT} slot today. Skipping to avoid duplicate.")
        return
    
    # Check if current time is within the configured time window
    if is_past_time_window(local_now, MESSAGE_SLOT):
        print(f"WARNING: Current time is past the configured time window ({get_time_window_str(MESSAGE_SLOT)})")
        print("Skipping message to avoid sending outdated content.")
        return
    
    if not is_within_time_window(local_now, MESSAGE_SLOT):
        print(f"WARNING: Current time is not within the configured time window ({get_time_window_str(MESSAGE_SLOT)})")
        print(f"Current time: {local_now.strftime('%H:%M')}, Window: {get_time_window_str(MESSAGE_SLOT)}")
        print("Proceeding anyway (GitHub Actions may have slight delays)...")
    
    include_evening_announcement = (
        MESSAGE_SLOT == "morning"
        and is_evening_announcement_day(local_now)
    )
    
    # Generate scheduled time (middle of window)
    window_start, window_end = get_time_window(MESSAGE_SLOT)
    scheduled_time = local_now.replace(
        hour=(window_start.hour + window_end.hour) // 2,
        minute=(window_start.minute + window_end.minute) // 2,
        second=0,
        microsecond=0
    )
    
    # Generate message
    print(f"Generating {MESSAGE_SLOT} message with Gemini...")
    message = generate_message(history, MESSAGE_SLOT, include_evening_announcement, get_time_window_str("evening"))
    print(f"Generated message: {message}")
    print(f"Message length: {len(message)} characters")

    # Fill calendar
    actual_sent_time = local_now
    success = await fill_calendar(message, SENDER_NAME)
    
    if success:
        # Only save to history if not in DRY_RUN mode
        if not DRY_RUN:
            history.append({
                "date": local_now.isoformat(),
                "text": message,
                "sender": SENDER_NAME,
                "slot": MESSAGE_SLOT,
                "scheduled_time": scheduled_time.isoformat(),
                "actual_sent_time": actual_sent_time.isoformat(),
                "status": "sent",
                "execution_id": execution_id
            })
            save_history(history)
            print("Message saved to history")
        else:
            print("DRY_RUN mode: Message NOT saved to history")
    else:
        print("Failed to send message")
        # Log failed attempt even in DRY_RUN for tracking
        if not DRY_RUN:
            history.append({
                "date": local_now.isoformat(),
                "text": message,
                "sender": SENDER_NAME,
                "slot": MESSAGE_SLOT,
                "scheduled_time": scheduled_time.isoformat(),
                "actual_sent_time": actual_sent_time.isoformat(),
                "status": "failed",
                "execution_id": execution_id
            })
            save_history(history)
            print("Failed attempt saved to history")
    
    print("=" * 50)
    print("Automation complete")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
