"""Agent tools for the LangGraph-based Playwright Healing Agent."""

import ast
import re
from typing import Annotated, Any, Optional

from langchain_core.tools import tool
from rich.console import Console

from .browser import BrowserManager
from .models import (
    DOMElement,
    ElementSearchResult,
    ExecutionResult,
    GoalValidation,
    ScriptModification,
    SelectorTestResult,
)

console = Console()

# Global browser manager instance (set by orchestrator)
_browser_manager: Optional[BrowserManager] = None


def set_browser_manager(manager: BrowserManager) -> None:
    """Set the global browser manager instance."""
    global _browser_manager
    _browser_manager = manager


def get_browser_manager() -> BrowserManager:
    """Get the global browser manager instance."""
    if _browser_manager is None:
        raise RuntimeError("Browser manager not initialized")
    return _browser_manager


# ============================================================================
# BROWSER TOOLS
# ============================================================================

@tool
async def execute_script(
    script_code: Annotated[str, "The full Playwright Python script code to execute"],
    url: Annotated[str, "The target URL to navigate to before running the script"],
    iteration: Annotated[int, "The current iteration number for tracking"] = 1,
) -> dict[str, Any]:
    """
    Execute a Playwright script and return the result.
    
    The script must define an async function: async def run(page): ...
    The function receives the Playwright page object and should perform automation steps.
    Returns execution status, any return value, and error details if failed.
    """
    console.print(f"[bold cyan]Executing script (iteration {iteration})...[/bold cyan]")
    
    browser = get_browser_manager()
    result = await browser.execute_script(script_code, url, iteration)
    
    # Convert to dict for LangGraph serialization
    return {
        "status": result.status.value,
        "return_value": result.return_value,
        "duration_ms": result.duration_ms,
        "iteration": result.iteration,
        "error": result.error.model_dump() if result.error else None,
        "visible_text": result.visible_text[:2000] if result.visible_text else None,
    }


@tool
async def analyze_page_dom(
    max_elements: Annotated[int, "Maximum number of elements to analyze"] = 50,
) -> dict[str, Any]:
    """
    Analyze the current page DOM and return interactive elements.
    
    Returns a list of buttons, links, inputs, and other interactive elements
    with their attributes and suggested selectors.
    Use this to understand the page structure before modifying selectors.
    """
    console.print("[cyan]Analyzing page DOM...[/cyan]")
    
    browser = get_browser_manager()
    elements = await browser.analyze_dom(max_elements)
    
    return {
        "element_count": len(elements),
        "elements": [
            {
                "tag": el.tag_name,
                "id": el.element_id,
                "text": el.text_content,
                "aria_label": el.aria_label,
                "role": el.aria_role,
                "suggested_selector": el.suggested_selector,
            }
            for el in elements
        ],
    }


@tool
async def find_elements_by_text(
    text: Annotated[str, "The text to search for in page elements"],
) -> dict[str, Any]:
    """
    Find elements on the page that contain specific text.
    
    Returns matching elements with their attributes and suggested selectors.
    Useful for finding buttons, links, or other elements by their visible text.
    """
    console.print(f"[cyan]Searching for elements with text: '{text}'[/cyan]")
    
    browser = get_browser_manager()
    result = await browser.find_elements_by_text(text)
    
    return {
        "query": result.query,
        "found_count": result.found_count,
        "elements": [
            {
                "tag": el.tag_name,
                "id": el.element_id,
                "text": el.text_content,
                "aria_label": el.aria_label,
                "suggested_selector": el.suggested_selector,
            }
            for el in result.elements
        ],
        "suggested_selectors": result.suggestions,
    }


@tool
async def test_selector(
    selector: Annotated[str, "The CSS or Playwright selector to test"],
) -> dict[str, Any]:
    """
    Test if a selector finds elements on the current page.
    
    Returns whether elements were found, if they're visible and enabled.
    Use this to validate a selector before modifying the script.
    """
    console.print(f"[cyan]Testing selector: {selector}[/cyan]")
    
    browser = get_browser_manager()
    result = await browser.test_selector(selector)
    
    return {
        "selector": result.selector,
        "found": result.found,
        "element_count": result.element_count,
        "is_visible": result.is_visible,
        "is_enabled": result.is_enabled,
        "element_info": result.element_info.model_dump() if result.element_info else None,
        "error": result.error,
    }


@tool
async def take_screenshot(
    name: Annotated[str, "Name for the screenshot file"],
) -> str:
    """
    Take a screenshot of the current page state.
    Returns the path where the screenshot was saved.
    """
    console.print(f"[cyan]Taking screenshot: {name}[/cyan]")
    
    browser = get_browser_manager()
    path = await browser.take_screenshot(name)
    
    return str(path)


@tool
async def get_page_state() -> dict[str, Any]:
    """
    Get the current page URL, title, and visible text.
    Use this to understand the current state of the page.
    """
    browser = get_browser_manager()
    page_info = await browser.get_page_info()
    visible_text = await browser.get_visible_text()
    
    return {
        "url": page_info["url"],
        "title": page_info["title"],
        "visible_text": visible_text[:3000] if visible_text else "",
    }


# ============================================================================
# SCRIPT MODIFICATION TOOLS
# ============================================================================

@tool
def modify_script(
    original_script: Annotated[str, "The current script code"],
    old_code: Annotated[str, "The exact code snippet to replace"],
    new_code: Annotated[str, "The new code snippet to insert"],
    explanation: Annotated[str, "Brief explanation of what this change does"],
) -> dict[str, Any]:
    """
    Modify a script by replacing a code snippet.
    
    Use this to fix selectors or modify logic in the script.
    The old_code must match exactly (including whitespace).
    Returns the modified script.
    """
    console.print(f"[cyan]Modifying script: {explanation}[/cyan]")
    
    if old_code not in original_script:
        return {
            "success": False,
            "error": f"Could not find code to replace: {old_code[:100]}...",
            "modified_script": original_script,
        }
    
    modified_script = original_script.replace(old_code, new_code, 1)
    
    # Validate syntax
    try:
        ast.parse(modified_script)
    except SyntaxError as e:
        return {
            "success": False,
            "error": f"Modified script has syntax error: {e}",
            "modified_script": original_script,
        }
    
    return {
        "success": True,
        "modified_script": modified_script,
        "explanation": explanation,
    }


@tool
def regenerate_script(
    goal: Annotated[str, "The goal the script should achieve"],
    url: Annotated[str, "The target URL"],
    dom_context: Annotated[str, "Summary of available interactive elements on the page"],
    error_history: Annotated[str, "Description of previous errors encountered"],
) -> str:
    """
    Generate a new Playwright script based on the goal and page context.
    
    This creates a fresh script when patching the existing script has failed.
    The script will use resilient selectors based on the DOM context provided.
    
    Returns the new script code.
    
    NOTE: This tool returns a TEMPLATE. The LLM should fill in the actual
    implementation based on the provided context.
    """
    console.print("[yellow]Regenerating script from scratch...[/yellow]")
    
    # This is a placeholder - the actual script generation happens in the LLM's response
    # The tool just provides the structure
    template = '''async def run(page):
    """
    Goal: {goal}
    Target URL: {url}
    
    Generated script - implement based on DOM context:
    {dom_context}
    
    Previous errors to avoid:
    {error_history}
    """
    # TODO: Implement automation steps
    # Use resilient selectors (aria-label, role, text content)
    # Include proper waits (wait_for_selector, wait_for_load_state)
    pass
'''
    
    return template.format(
        goal=goal,
        url=url,
        dom_context=dom_context[:1000],
        error_history=error_history[:500],
    )


@tool
def validate_script_syntax(
    script_code: Annotated[str, "The Python script code to validate"],
) -> dict[str, Any]:
    """
    Validate that a Python script has correct syntax.
    Also checks for unsafe operations (os, subprocess, eval).
    """
    console.print("[cyan]Validating script syntax...[/cyan]")
    
    # Check for dangerous patterns
    dangerous_patterns = [
        r'\bos\.',
        r'\bsubprocess\.',
        r'\beval\s*\(',
        r'\bexec\s*\(',
        r'\b__import__\s*\(',
        r'\bopen\s*\(',
    ]
    
    for pattern in dangerous_patterns:
        if re.search(pattern, script_code):
            return {
                "valid": False,
                "error": f"Unsafe operation detected matching pattern: {pattern}",
            }
    
    # Check syntax
    try:
        ast.parse(script_code)
    except SyntaxError as e:
        return {
            "valid": False,
            "error": f"Syntax error at line {e.lineno}: {e.msg}",
        }
    
    # Check for run function
    if "async def run(page)" not in script_code and "async def run(" not in script_code:
        return {
            "valid": False,
            "error": "Script must define 'async def run(page):' function",
        }
    
    return {
        "valid": True,
        "error": None,
    }


# ============================================================================
# TOOL LIST FOR LANGGRAPH
# ============================================================================

ALL_TOOLS = [
    execute_script,
    analyze_page_dom,
    find_elements_by_text,
    test_selector,
    take_screenshot,
    get_page_state,
    modify_script,
    validate_script_syntax,
]
