"""
DOM Inspection Script for Advent with Friends
Captures DOM elements at different stages to identify success indicators.
"""
import asyncio
import os
from datetime import datetime
from playwright.async_api import async_playwright
from dotenv import load_dotenv

load_dotenv()

CALENDAR_URL = os.getenv("CALENDAR_URL", "https://adventwithfriends.cool/c/68sbacek")
DIAGNOSTICS_DIR = "diagnostics"

def ensure_diagnostics_dir():
    """Create diagnostics directory if it doesn't exist."""
    if not os.path.exists(DIAGNOSTICS_DIR):
        os.makedirs(DIAGNOSTICS_DIR)

def save_html(content, filename):
    """Save HTML content to diagnostics directory."""
    ensure_diagnostics_dir()
    filepath = os.path.join(DIAGNOSTICS_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Saved: {filepath}")

def save_text(content, filename):
    """Save text content to diagnostics directory."""
    ensure_diagnostics_dir()
    filepath = os.path.join(DIAGNOSTICS_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Saved: {filepath}")

async def inspect_page():
    """Inspect Advent with Friends page and capture DOM at different stages."""
    print("=" * 60)
    print("DOM Inspection - Advent with Friends")
    print("=" * 60)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        try:
            # Stage 1: Initial calendar page
            print("\n[Stage 1] Loading calendar page...")
            await page.goto(CALENDAR_URL, wait_until="networkidle")
            await page.wait_for_timeout(2000)
            
            html = await page.content()
            save_html(html, "01_initial_calendar.html")
            
            # Capture page info
            page_info = f"""
Stage 1: Initial Calendar Page
URL: {page.url}
Title: {await page.title()}
"""
            save_text(page_info, "01_initial_calendar_info.txt")
            
            # Look for empty boxes
            empty_boxes = await page.query_selector_all('.door.empty')
            filled_boxes = await page.query_selector_all('.door.filled')
            
            boxes_info = f"""
Empty boxes found: {len(empty_boxes)}
Filled boxes found: {len(filled_boxes)}
"""
            save_text(boxes_info, "01_boxes_count.txt")
            
            if not empty_boxes:
                print("No empty boxes available. Cannot proceed with inspection.")
                await browser.close()
                return
            
            # Stage 2: Click on an empty box
            print("\n[Stage 2] Clicking on an empty box...")
            target_box = empty_boxes[0]
            box_text = await target_box.inner_text()
            print(f"Clicking on box: {box_text[:50]}")
            
            await target_box.click()
            await page.wait_for_timeout(2000)
            
            html = await page.content()
            save_html(html, "02_empty_box_opened.html")
            
            page_info = f"""
Stage 2: Empty Box Opened
URL: {page.url}
Title: {await page.title()}
Box text: {box_text}
"""
            save_text(page_info, "02_empty_box_info.txt")
            
            # Stage 3: Form appears
            print("\n[Stage 3] Inspecting form...")
            
            # Check for form elements
            textarea = await page.query_selector('#f-text')
            name_input = await page.query_selector('#f-from')
            submit_btn = await page.query_selector('.btn.big')
            
            form_info = f"""
Stage 3: Form Elements
Textarea (#f-text): {'Found' if textarea else 'NOT FOUND'}
Name input (#f-from): {'Found' if name_input else 'NOT FOUND'}
Submit button (.btn.big): {'Found' if submit_btn else 'NOT FOUND'}
"""
            save_text(form_info, "03_form_elements.txt")
            
            if textarea:
                textarea_placeholder = await textarea.get_attribute('placeholder')
                save_text(f"Textarea placeholder: {textarea_placeholder}", "03_textarea_placeholder.txt")
            
            if submit_btn:
                submit_text = await submit_btn.inner_text()
                save_text(f"Submit button text: {submit_text}", "03_submit_button_text.txt")
            
            # Fill the form (for inspection, not submission)
            print("\n[Stage 4] Filling form (inspection only)...")
            if textarea:
                await textarea.fill("Test message for inspection - DO NOT SUBMIT")
            if name_input:
                await name_input.fill("Inspector")
            
            await page.wait_for_timeout(1000)
            
            html = await page.content()
            save_html(html, "04_form_filled.html")
            
            # Stage 5: Check for filled boxes (if any)
            if filled_boxes:
                print("\n[Stage 5] Inspecting a filled box...")
                filled_box = filled_boxes[0]
                filled_text = await filled_box.inner_text()
                print(f"Clicking on filled box: {filled_text[:50]}")
                
                await filled_box.click()
                await page.wait_for_timeout(2000)
                
                html = await page.content()
                save_html(html, "05_filled_box_opened.html")
                
                # Check for multi-message modal
                add_btn = await page.query_selector('#mu-add')
                modal_info = f"""
Stage 5: Filled Box
Multi-message button (#mu-add): {'Found' if add_btn else 'NOT FOUND'}
"""
                save_text(modal_info, "05_filled_box_modal.txt")
                
                if add_btn:
                    add_text = await add_btn.inner_text()
                    save_text(f"Add button text: {add_text}", "05_add_button_text.txt")
            
            print("\n[Stage 6] Capturing all buttons and links...")
            all_buttons = await page.query_selector_all('button')
            buttons_info = "All buttons on page:\n"
            for i, btn in enumerate(all_buttons[:20]):  # Limit to first 20
                text = await btn.inner_text()
                buttons_info += f"{i}. '{text}'\n"
            save_text(buttons_info, "06_all_buttons.txt")
            
            # Capture all text content
            body_text = await page.evaluate('() => document.body.innerText')
            save_text(body_text, "07_page_text_content.txt")
            
            print("\n" + "=" * 60)
            print("Inspection complete. Results saved to diagnostics/")
            print("=" * 60)
            print("\nIMPORTANT: This was a READ-ONLY inspection.")
            print("No message was submitted to the calendar.")
            print("Review the HTML files in diagnostics/ to identify success indicators.")
            
        except Exception as e:
            print(f"Error during inspection: {e}")
            error_info = f"Error: {e}\n"
            save_text(error_info, "error_log.txt")
        
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(inspect_page())
