"""
Daily Advent Calendar Message Automation
Generates personalized messages via Google Gemini and sends them to Advent with Friends calendar.
"""
import os
import json
import asyncio
import random
from datetime import datetime
from pathlib import Path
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

HISTORY_FILE = "messages_history.json"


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


def generate_message(history):
    """
    Generate a personalized message for Khezia using Google Gemini.
    Maximum 250 characters to respect site limit (280 chars).
    """
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    # Build context from history to avoid repetition
    previous_messages = "\n".join([f"- {msg['text']}" for msg in history[-10:]])

    prompt = f"""Écris un petit mot spontané, chaleureux et un peu drôle pour Khezia, à glisser dans un calendrier de l'Avent.
L'idée est de lui décrocher un vrai sourire avec un ton vivant, naturel et jamais forcé, comme un message envoyé à quelqu'un qu'on apprécie.

Contraintes :
- Maximum 250 caractères (à respecter strictement).
- Français fluide, naturel et bien écrit, avec une tournure légère et vivante.
- Évite les clichés lourdement « IA » ou les blagues tirées par les cheveux.
- Pas de guillemets autour du texte, pas d'introduction ni de conclusion.
- Doit être vraiment différent de ce qui a déjà été écrit :
{previous_messages}

Inspiration pour l'esprit (pas à copier) : "Juste pour me faire un sourire en jour j"

Donne uniquement le message, rien d'autre."""
    
#     prompt = f"""Génère un message court, chaleureux, original et drôle pour Khezia dans le cadre d'un calendrier de l'Avent.
# Le but est de la faire sourire avec des phrases ou des mots amusants.
# Le message doit être:
# - Maximum 250 caractères (strict)
# - Sans guillemets ni texte d'introduction
# - Drôle, léger et souriant - quelque chose qui lui fera sourire
# - Chaleureux, drôle ou touchant
# - Unique et différent de ces messages précédents:
# {previous_messages}

# Exemple du style attendu: "Juste pour me faire un sourire en jour j"

# Réponds UNIQUEMENT avec le message, sans autre texte."""

    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=types.Content(
                parts=[types.Part(text=prompt)],
            ),
        )
        message = response.text.strip()
        
        # Remove quotes if present
        message = message.strip('"\'').strip()
        
        # Ensure length limit
        if len(message) > 250:
            message = message[:250]
        
        return message
    except Exception as e:
        print(f"Error generating message: {e}")
        # Fallback message
        return "Joyeux décembre Khezia ! 🎄✨"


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
    print("=" * 50)
    
    # Validate API key
    if not GEMINI_API_KEY:
        print("ERROR: GEMINI_API_KEY environment variable not set")
        return
    
    # Load history
    history = load_history()
    print(f"Loaded {len(history)} previous messages from history")
    
    # Generate message
    print("Generating message with Gemini...")
    message = generate_message(history)
    print(f"Generated message: {message}")
    print(f"Message length: {len(message)} characters")
    
    # Add random delay for human-like timing (between 6h and 8h45)
    if not DRY_RUN:
        delay_minutes = random.randint(360, 525)  # 6h (360min) to 8h45 (525min)
        delay_seconds = delay_minutes * 60
        print(f"Adding random delay of {delay_minutes} minutes ({delay_seconds} seconds) for human-like timing...")
        await asyncio.sleep(delay_seconds)
        print("Delay complete, proceeding with message sending...")
    else:
        print("DRY_RUN mode: skipping random delay")
    
    # Fill calendar
    success = await fill_calendar(message, SENDER_NAME)
    
    if success:
        # Save to history
        history.append({
            "date": datetime.now().isoformat(),
            "text": message,
            "sender": SENDER_NAME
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
