"""Browser manager for Playwright automation."""

import asyncio
import re
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

from bs4 import BeautifulSoup, Tag
from playwright.async_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    async_playwright,
    Error as PlaywrightError,
    TimeoutError as PlaywrightTimeoutError,
)
from rich.console import Console

from config import config
from .models import (
    DOMElement,
    ElementSearchResult,
    ErrorContext,
    ErrorType,
    ExecutionResult,
    ExecutionStatus,
    SelectorTestResult,
)

console = Console()


class BrowserManager:
    """Manages Playwright browser instance and provides utility methods."""
    
    def __init__(self, report_dir: Optional[Path] = None):
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.report_dir = report_dir or Path("reports") / datetime.now().strftime("%Y-%m-%d_%H%M%S")
        
        # Event logs
        self.console_logs: list[str] = []
        self.network_errors: list[str] = []
        
        # Ensure report directories exist
        self.screenshots_dir = self.report_dir / "screenshots"
        self.dom_dir = self.report_dir / "dom_snapshots"
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.dom_dir.mkdir(parents=True, exist_ok=True)
    
    async def start(self) -> None:
        """Start the browser in headed mode."""
        console.print("[cyan]Starting browser...[/cyan]")
        
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=config.HEADLESS,
            slow_mo=config.SLOW_MO_MS,
        )
        self.context = await self.browser.new_context(
            viewport={"width": 1280, "height": 720},
        )
        self.page = await self.context.new_page()
        
        # Set up event listeners
        self.page.on("console", self._on_console)
        self.page.on("pageerror", self._on_page_error)
        self.page.on("requestfailed", self._on_request_failed)
        
        # Set timeouts
        self.page.set_default_timeout(config.DEFAULT_TIMEOUT)
        self.page.set_default_navigation_timeout(config.NAVIGATION_TIMEOUT)
        
        console.print("[green]Browser started[/green]")
    
    async def stop(self) -> None:
        """Stop the browser."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        console.print("[yellow]Browser stopped[/yellow]")
    
    def _on_console(self, msg) -> None:
        """Handle console messages."""
        self.console_logs.append(f"[{msg.type}] {msg.text}")
    
    def _on_page_error(self, error) -> None:
        """Handle page errors."""
        self.network_errors.append(f"Page Error: {error}")
    
    def _on_request_failed(self, request) -> None:
        """Handle failed network requests."""
        self.network_errors.append(f"Request Failed: {request.url} - {request.failure}")
    
    async def navigate(self, url: str) -> bool:
        """Navigate to a URL."""
        try:
            console.print(f"[cyan]Navigating to {url}[/cyan]")
            await self.page.goto(url, wait_until="domcontentloaded")
            await self.page.wait_for_load_state("networkidle", timeout=10000)
            return True
        except PlaywrightTimeoutError:
            console.print("[yellow]Network idle timeout, continuing...[/yellow]")
            return True
        except Exception as e:
            console.print(f"[red]Navigation failed: {e}[/red]")
            return False
    
    async def take_screenshot(self, name: str) -> Path:
        """Take a screenshot and save it."""
        path = self.screenshots_dir / f"{name}.png"
        await self.page.screenshot(path=path, full_page=False)
        return path
    
    async def save_dom_snapshot(self, name: str) -> Path:
        """Save the current DOM to a file."""
        path = self.dom_dir / f"{name}.html"
        content = await self.page.content()
        path.write_text(content, encoding="utf-8")
        return path
    
    async def get_visible_text(self) -> str:
        """Get visible text from the page."""
        try:
            text = await self.page.inner_text("body")
            # Clean up whitespace
            text = re.sub(r'\s+', ' ', text).strip()
            # Truncate if too long
            if len(text) > 5000:
                text = text[:5000] + "..."
            return text
        except Exception:
            return ""
    
    async def get_page_info(self) -> dict[str, str]:
        """Get current page URL and title."""
        return {
            "url": self.page.url,
            "title": await self.page.title(),
        }
    
    async def analyze_dom(self, max_elements: int = 100) -> list[DOMElement]:
        """Analyze DOM and return interactive elements."""
        content = await self.page.content()
        soup = BeautifulSoup(content, "lxml")
        
        elements: list[DOMElement] = []
        
        # Find interactive elements
        interactive_tags = ["button", "a", "input", "select", "textarea", "form"]
        interactive_roles = ["button", "link", "textbox", "checkbox", "radio", "combobox", "menuitem"]
        
        # Find by tag
        for tag in interactive_tags:
            for el in soup.find_all(tag):
                if len(elements) >= max_elements:
                    break
                dom_el = self._parse_element(el)
                if dom_el:
                    elements.append(dom_el)
        
        # Find by role
        for el in soup.find_all(attrs={"role": interactive_roles}):
            if len(elements) >= max_elements:
                break
            dom_el = self._parse_element(el)
            if dom_el and dom_el not in elements:
                elements.append(dom_el)
        
        # Find by aria-label (often interactive)
        for el in soup.find_all(attrs={"aria-label": True}):
            if len(elements) >= max_elements:
                break
            dom_el = self._parse_element(el)
            if dom_el and dom_el not in elements:
                elements.append(dom_el)
        
        return elements
    
    def _parse_element(self, el: Tag) -> Optional[DOMElement]:
        """Parse a BeautifulSoup element into DOMElement."""
        if not isinstance(el, Tag):
            return None
        
        # Get text content
        text = el.get_text(strip=True)
        if len(text) > 100:
            text = text[:100] + "..."
        
        # Get data attributes
        data_attrs = {k: v for k, v in el.attrs.items() if k.startswith("data-")}
        
        # Build suggested selector
        selector = self._build_selector(el)
        
        return DOMElement(
            tag_name=el.name,
            element_id=el.get("id"),
            name=el.get("name"),
            classes=el.get("class", []) if isinstance(el.get("class"), list) else [],
            text_content=text if text else None,
            aria_label=el.get("aria-label"),
            aria_role=el.get("role"),
            placeholder=el.get("placeholder"),
            href=el.get("href"),
            input_type=el.get("type") if el.name == "input" else None,
            data_attributes=data_attrs,
            suggested_selector=selector,
        )
    
    def _build_selector(self, el: Tag) -> str:
        """Build a resilient selector for an element."""
        # Priority: id > aria-label > name > text content > tag+class
        
        if el.get("id"):
            return f"#{el.get('id')}"
        
        if el.get("aria-label"):
            return f'[aria-label="{el.get("aria-label")}"]'
        
        if el.get("name"):
            return f'{el.name}[name="{el.get("name")}"]'
        
        if el.get("role"):
            text = el.get_text(strip=True)[:30] if el.get_text(strip=True) else ""
            if text:
                return f'{el.name}[role="{el.get("role")}"]:has-text("{text}")'
            return f'{el.name}[role="{el.get("role")}"]'
        
        text = el.get_text(strip=True)
        if text and len(text) < 50:
            return f'{el.name}:has-text("{text}")'
        
        classes = el.get("class", [])
        if classes:
            class_selector = ".".join(classes[:2])  # First 2 classes
            return f"{el.name}.{class_selector}"
        
        return el.name
    
    async def find_elements_by_text(self, text: str) -> ElementSearchResult:
        """Find elements containing specific text."""
        elements: list[DOMElement] = []
        suggestions: list[str] = []
        
        try:
            # Use Playwright's text selector
            locator = self.page.get_by_text(text, exact=False)
            count = await locator.count()
            
            for i in range(min(count, 10)):  # Max 10 results
                el = locator.nth(i)
                try:
                    tag = await el.evaluate("el => el.tagName.toLowerCase()")
                    inner_text = await el.inner_text()
                    aria_label = await el.get_attribute("aria-label")
                    el_id = await el.get_attribute("id")
                    
                    dom_el = DOMElement(
                        tag_name=tag,
                        element_id=el_id,
                        text_content=inner_text[:100] if inner_text else None,
                        aria_label=aria_label,
                        suggested_selector=f'text="{text}"' if i == 0 else f'text="{text}" >> nth={i}',
                    )
                    elements.append(dom_el)
                    
                    # Generate selector suggestions
                    if el_id:
                        suggestions.append(f'#{el_id}')
                    if aria_label:
                        suggestions.append(f'[aria-label="{aria_label}"]')
                    suggestions.append(f'{tag}:has-text("{text}")')
                except Exception:
                    continue
            
            return ElementSearchResult(
                query=text,
                found_count=count,
                elements=elements,
                suggestions=list(set(suggestions))[:5],
            )
        except Exception as e:
            return ElementSearchResult(
                query=text,
                found_count=0,
                elements=[],
                suggestions=[f"Error searching: {e}"],
            )
    
    async def test_selector(self, selector: str) -> SelectorTestResult:
        """Test if a selector works and get element info."""
        try:
            locator = self.page.locator(selector)
            count = await locator.count()
            
            if count == 0:
                return SelectorTestResult(
                    selector=selector,
                    found=False,
                    element_count=0,
                    error="No elements found",
                )
            
            # Get info about first matching element
            first = locator.first
            is_visible = await first.is_visible()
            is_enabled = await first.is_enabled()
            
            tag = await first.evaluate("el => el.tagName.toLowerCase()")
            text = await first.inner_text() if await first.is_visible() else None
            aria_label = await first.get_attribute("aria-label")
            el_id = await first.get_attribute("id")
            
            element_info = DOMElement(
                tag_name=tag,
                element_id=el_id,
                text_content=text[:100] if text else None,
                aria_label=aria_label,
                suggested_selector=selector,
            )
            
            return SelectorTestResult(
                selector=selector,
                found=True,
                element_count=count,
                element_info=element_info,
                is_visible=is_visible,
                is_enabled=is_enabled,
            )
        except Exception as e:
            return SelectorTestResult(
                selector=selector,
                found=False,
                element_count=0,
                error=str(e),
            )
    
    async def execute_script(
        self,
        script_code: str,
        url: str,
        iteration: int = 1,
    ) -> ExecutionResult:
        """Execute a Playwright script and capture results."""
        start_time = datetime.now()
        self.console_logs.clear()
        self.network_errors.clear()
        
        # Take screenshot before
        screenshot_before = await self.take_screenshot(f"attempt_{iteration}_before")
        
        try:
            # Navigate to URL
            await self.navigate(url)
            
            # Parse and execute the script
            # Script should define: async def run(page): ...
            namespace = {"page": self.page, "asyncio": asyncio}
            exec(script_code, namespace)
            
            if "run" not in namespace:
                raise ValueError("Script must define 'async def run(page):' function")
            
            user_func = namespace["run"]
            
            console.print(f"[cyan]Executing script (attempt {iteration})...[/cyan]")
            result = await user_func(self.page)
            
            # Take screenshot after
            screenshot_after = await self.take_screenshot(f"attempt_{iteration}_after")
            
            # Get page state
            visible_text = await self.get_visible_text()
            dom_snapshot = await self.page.content()
            
            duration = int((datetime.now() - start_time).total_seconds() * 1000)
            
            console.print(f"[green]Script executed successfully[/green]")
            
            return ExecutionResult(
                status=ExecutionStatus.SUCCESS,
                return_value=result,
                duration_ms=duration,
                screenshot_before=screenshot_before,
                screenshot_after=screenshot_after,
                dom_snapshot=dom_snapshot[:50000] if dom_snapshot else None,  # Truncate
                visible_text=visible_text,
                iteration=iteration,
            )
            
        except PlaywrightTimeoutError as e:
            console.print(f"[red]Timeout error: {e}[/red]")
            return await self._create_error_result(
                e, ErrorType.TIMEOUT, start_time, screenshot_before, iteration
            )
        except PlaywrightError as e:
            console.print(f"[red]Playwright error: {e}[/red]")
            error_type = ErrorType.SELECTOR_NOT_FOUND if "selector" in str(e).lower() else ErrorType.SCRIPT_ERROR
            return await self._create_error_result(
                e, error_type, start_time, screenshot_before, iteration
            )
        except Exception as e:
            console.print(f"[red]Script error: {e}[/red]")
            return await self._create_error_result(
                e, ErrorType.SCRIPT_ERROR, start_time, screenshot_before, iteration
            )
    
    async def _create_error_result(
        self,
        exception: Exception,
        error_type: ErrorType,
        start_time: datetime,
        screenshot_before: Path,
        iteration: int,
    ) -> ExecutionResult:
        """Create an ExecutionResult for an error case."""
        # Take screenshot at failure point
        screenshot_after = await self.take_screenshot(f"attempt_{iteration}_error")
        
        # Save DOM at failure
        dom_path = await self.save_dom_snapshot(f"attempt_{iteration}_error")
        
        # Extract failed selector from error message
        failed_selector = self._extract_selector_from_error(str(exception))
        
        # Get page info
        page_info = await self.get_page_info()
        
        duration = int((datetime.now() - start_time).total_seconds() * 1000)
        
        error_context = ErrorContext(
            error_type=error_type,
            exception_type=type(exception).__name__,
            exception_message=str(exception),
            traceback=traceback.format_exc(),
            failed_selector=failed_selector,
            page_url=page_info["url"],
            page_title=page_info["title"],
            dom_snapshot_path=dom_path,
            screenshot_path=screenshot_after,
            console_logs=self.console_logs.copy(),
            network_errors=self.network_errors.copy(),
        )
        
        return ExecutionResult(
            status=ExecutionStatus.FAILED,
            error=error_context,
            duration_ms=duration,
            screenshot_before=screenshot_before,
            screenshot_after=screenshot_after,
            iteration=iteration,
        )
    
    def _extract_selector_from_error(self, error_message: str) -> Optional[str]:
        """Try to extract the failed selector from an error message."""
        # Common patterns in Playwright errors
        patterns = [
            r'selector "([^"]+)"',
            r"locator\('([^']+)'\)",
            r'waiting for ([^\s]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, error_message)
            if match:
                return match.group(1)
        
        return None
