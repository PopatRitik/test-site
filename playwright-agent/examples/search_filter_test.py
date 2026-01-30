"""
Test script for Product Search site V1.
This script uses specific selectors that will be changed in V2 to test the bot's self-healing capabilities.

Selectors used (V1):
- #search-input (search input field)
- .search-btn (search button)
- .filter-checkbox (category filter checkboxes)
- .product-card (product cards)
- .add-to-cart-btn (add to cart button)
- .cart-count (cart counter)

Goal: Search for 'laptop', filter by Electronics, and add a product to cart.
"""

async def run(page):
    # Step 1: Type search query in the search input
    search_input = page.locator("#search-input")
    await search_input.fill("laptop")
    
    # Step 2: Click the search button
    search_btn = page.locator(".search-btn")
    await search_btn.click()
    
    # Step 3: Wait for results to filter
    await page.wait_for_timeout(500)
    
    # Step 4: Check the "Electronics" category filter
    # Find the checkbox for Electronics category
    electronics_filter = page.locator(".filter-checkbox").first
    await electronics_filter.check()
    
    # Step 5: Wait for filter to apply
    await page.wait_for_timeout(500)
    
    # Step 6: Verify product cards are displayed
    product_cards = page.locator(".product-card")
    count = await product_cards.count()
    print(f"Found {count} products after filtering")
    
    # Step 7: Click "Add to Cart" on the first product
    add_to_cart_btn = page.locator(".add-to-cart-btn").first
    await add_to_cart_btn.click()
    
    # Step 8: Verify cart count updated
    await page.wait_for_timeout(500)
    cart_count = page.locator(".cart-count")
    cart_value = await cart_count.text_content()
    print(f"Cart count: {cart_value}")
    
    # Step 9: Verify notification appeared
    notification = page.locator(".notification")
    if await notification.is_visible():
        notification_text = await notification.text_content()
        print(f"Notification: {notification_text}")
    
    return {
        "products_found": count,
        "cart_count": cart_value,
        "success": int(cart_value) > 0
    }
