"""Script to inspect Advent with Friends page DOM structure"""
import asyncio
from playwright.async_api import async_playwright

async def inspect_page():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        print("Navigating to calendar page...")
        await page.goto('https://adventwithfriends.cool/c/68sbacek')
        
        # Wait for page to load
        await page.wait_for_load_state('networkidle')
        
        print("\n=== Page Title ===")
        print(await page.title())
        
        print("\n=== Looking for calendar boxes ===")
        # Try to find calendar boxes
        boxes = await page.query_selector_all('[class*="box"], [class*="day"], [class*="cell"], [data-day]')
        print(f"Found {len(boxes)} potential box elements")
        
        for i, box in enumerate(boxes[:5]):  # Show first 5
            print(f"\nBox {i+1}:")
            print(f"  Tag: {await box.evaluate('el => el.tagName')}")
            print(f"  Class: {await box.get_attribute('class')}")
            print(f"  ID: {await box.get_attribute('id')}")
            print(f"  Text: {await box.inner_text()[:100]}")
        
        print("\n=== Looking for available/empty boxes ===")
        # Try different selectors for empty boxes
        selectors = [
            '[class*="empty"]',
            '[class*="available"]',
            '[class*="free"]',
            '[aria-label*="empty"]',
            '[aria-label*="disponible"]',
            'button:not([disabled])',
            '.day:not(.filled)',
            '.box:not(.filled)'
        ]
        
        empty_box = None
        filled_box = None
        for selector in selectors:
            elements = await page.query_selector_all(selector)
            if elements:
                print(f"Selector '{selector}' found {len(elements)} elements")
                if not empty_box and elements:
                    empty_box = elements[0]
        
        # Also look for filled boxes to test
        filled_boxes = await page.query_selector_all('.door.filled')
        if filled_boxes:
            filled_box = filled_boxes[0]
            print(f"\nFound {len(filled_boxes)} filled boxes")
        
        # Click on first empty box to reveal form
        if empty_box:
            print("\n=== Clicking on first empty box ===")
            print(f"Box class: {await empty_box.get_attribute('class')}")
            box_text = await empty_box.inner_text()
            print(f"Box text: {box_text[:100]}")
            await empty_box.click()
            await page.wait_for_timeout(2000)  # Wait for form to appear
        
        print("\n=== Looking for message input ===")
        textarea = await page.query_selector('textarea')
        if textarea:
            print(f"Found textarea: class={await textarea.get_attribute('class')}, id={await textarea.get_attribute('id')}")
        
        print("\n=== Looking for sender name input ===")
        inputs = await page.query_selector_all('input[type="text"], input[name*="name"], input[name*="sender"]')
        print(f"Found {len(inputs)} text inputs")
        for inp in inputs:
            print(f"  Input: name={await inp.get_attribute('name')}, id={await inp.get_attribute('id')}, placeholder={await inp.get_attribute('placeholder')}")
        
        print("\n=== Looking for submit button ===")
        buttons = await page.query_selector_all('button[type="submit"], button:has-text("Envoyer"), button:has-text("Valider"), button:has-text("Emballer")')
        print(f"Found {len(buttons)} submit buttons")
        for btn in buttons:
            btn_text = await btn.inner_text()
            print(f"  Button: text={btn_text[:50]}, class={await btn.get_attribute('class')}")
        
        print("\n=== Saving full HTML to file ===")
        content = await page.content()
        with open('page_html.html', 'w', encoding='utf-8') as f:
            f.write(content)
        print("Saved to page_html.html")
        
        print("\n=== Looking for all forms ===")
        forms = await page.query_selector_all('form')
        print(f"Found {len(forms)} forms")
        
        print("\n=== Looking for all textareas ===")
        textareas = await page.query_selector_all('textarea')
        print(f"Found {len(textareas)} textareas")
        for i, ta in enumerate(textareas):
            print(f"  Textarea {i}: class={await ta.get_attribute('class')}, id={await ta.get_attribute('id')}, name={await ta.get_attribute('name')}, placeholder={await ta.get_attribute('placeholder')}")
        
        print("\n=== Looking for all inputs ===")
        all_inputs = await page.query_selector_all('input')
        print(f"Found {len(all_inputs)} inputs")
        for i, inp in enumerate(all_inputs):
            print(f"  Input {i}: type={await inp.get_attribute('type')}, name={await inp.get_attribute('name')}, id={await inp.get_attribute('id')}, placeholder={await inp.get_attribute('placeholder')}")
        
        print("\n=== Looking for all buttons ===")
        all_buttons = await page.query_selector_all('button')
        print(f"Found {len(all_buttons)} buttons")
        for i, btn in enumerate(all_buttons):
            btn_text = await btn.inner_text()
            print(f"  Button {i}: text={btn_text[:50]}, class={await btn.get_attribute('class')}, type={await btn.get_attribute('type')}")
        
        # Test clicking on a filled box to see if multiple messages are possible
        if filled_box:
            print("\n=== Testing click on filled box ===")
            print(f"Filled box class: {await filled_box.get_attribute('class')}")
            filled_text = await filled_box.inner_text()
            print(f"Filled box text: {filled_text[:100]}")
            
            # Close current form if open
            close_btn = await page.query_selector('.close')
            if close_btn:
                await close_btn.click()
                await page.wait_for_timeout(1000)
            
            # Click on filled box
            await filled_box.click()
            await page.wait_for_timeout(2000)
            
            # Check if form appears or if it shows the existing message
            print("\n=== After clicking filled box ===")
            textareas_after = await page.query_selector_all('textarea')
            print(f"Textareas found: {len(textareas_after)}")
            
            # Look for any "add message" buttons or links
            add_buttons = await page.query_selector_all('button:has-text("Ajouter"), button:has-text("Add"), a:has-text("Ajouter"), a:has-text("message")')
            print(f"Add message buttons found: {len(add_buttons)}")
            
            # Look for any forms
            forms_after = await page.query_selector_all('form')
            print(f"Forms found: {len(forms_after)}")
            
            # Save page content to analyze
            content_filled = await page.content()
            with open('filled_box_page.html', 'w', encoding='utf-8') as f:
                f.write(content_filled)
            print("Saved filled box page to filled_box_page.html")
            
            # Look for any text indicating multiple messages possible
            if "ajouter" in content_filled.lower() or "add" in content_filled.lower():
                print("Found 'add' or 'ajouter' in page content - might support multiple messages")
            
            if textareas_after:
                print("Form appeared - multiple messages might be possible!")
            else:
                print("No form appeared - checking for other options...")
        
        print("\n\nPress Enter to close browser...")
        input()
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(inspect_page())
