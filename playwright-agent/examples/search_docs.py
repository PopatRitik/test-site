"""
Example Playwright script for testing the self-healing agent.

This script searches for "playwright" on the Playwright documentation site.
It uses some selectors that might need healing on different versions of the site.

Usage:
    python main.py --script examples/search_docs.py \
                   --url "https://playwright.dev" \
                   --goal "Search for 'selectors' in the documentation and find the results"
"""


async def run(page):
    """
    Search for a term in Playwright documentation.
    
    Args:
        page: Playwright page object
        
    Returns:
        List of search result titles found
    """
    # Wait for page to load
    await page.wait_for_load_state("domcontentloaded")
    
    # Click the search button (this selector might need healing)
    search_button = page.locator('button.DocSearch')
    await search_button.click()
    
    # Wait for search modal to appear
    await page.wait_for_selector('.DocSearch-Modal', timeout=5000)
    
    # Type search query
    search_input = page.locator('.DocSearch-Input')
    await search_input.fill('selectors')
    
    # Wait for results
    await page.wait_for_selector('.DocSearch-Hits', timeout=5000)
    
    # Extract result titles
    results = await page.locator('.DocSearch-Hit-title').all_text_contents()
    
    print(f"Found {len(results)} results")
    for i, result in enumerate(results[:5], 1):
        print(f"  {i}. {result}")
    
    return results[:5]
