"""
Example: Script with intentionally broken selector.

This script has a broken selector that the agent will need to heal.
Used for testing the self-healing capabilities.

Usage:
    python main.py --script examples/broken_selector.py \
                   --url "https://demo.playwright.dev/todomvc" \
                   --goal "Add a todo item called 'Test self-healing'"
"""


async def run(page):
    """
    Add a todo item - but with a BROKEN selector.
    
    The selector '.todo-input-that-does-not-exist' is intentionally wrong.
    The agent should detect this failure and heal it to use '.new-todo'.
    
    Args:
        page: Playwright page object
        
    Returns:
        The added todo item text
    """
    # Wait for page to load
    await page.wait_for_load_state("networkidle")
    
    # THIS SELECTOR IS INTENTIONALLY BROKEN
    # The correct selector is '.new-todo'
    input_field = page.locator('.todo-input-that-does-not-exist')
    
    # This will fail, triggering the healing process
    await input_field.fill('Test self-healing')
    await input_field.press('Enter')
    
    # Verify item was added
    items = await page.locator('.todo-list li').all_text_contents()
    
    return items[-1] if items else None
