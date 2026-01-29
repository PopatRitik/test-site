"""
Example: Add items to TodoMVC app.

This script adds some todo items to the Playwright TodoMVC demo.
Good for testing the self-healing agent with a stable test site.

Usage:
    python main.py --script examples/todomvc.py \
                   --url "https://demo.playwright.dev/todomvc" \
                   --goal "Add 3 todo items: Buy groceries, Walk the dog, Learn Playwright"
"""


async def run(page):
    """
    Add todo items to the TodoMVC app.
    
    Args:
        page: Playwright page object
        
    Returns:
        List of added todo items
    """
    # Wait for page to load
    await page.wait_for_load_state("networkidle")
    
    # Todo items to add
    todos = [
        "Buy groceries",
        "Walk the dog", 
        "Learn Playwright",
    ]
    
    added_items = []
    
    for todo in todos:
        # Find the input field (might need healing if class changes)
        input_field = page.locator('.new-todo')
        
        # Type the todo item
        await input_field.fill(todo)
        
        # Press Enter to add
        await input_field.press('Enter')
        
        # Wait a moment for item to be added
        await page.wait_for_timeout(200)
        
        added_items.append(todo)
        print(f"Added: {todo}")
    
    # Verify items were added
    todo_list = await page.locator('.todo-list li').all_text_contents()
    print(f"\nTodo list now contains {len(todo_list)} items:")
    for item in todo_list:
        print(f"  - {item}")
    
    return added_items
