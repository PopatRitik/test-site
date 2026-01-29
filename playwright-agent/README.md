# Self-Healing Playwright Agent

An AI-powered agent that executes Playwright scripts in **headed mode** (visible browser), validates results against natural language goals, and automatically heals broken scripts using LLM-based reasoning.

## Features

- 🔍 **Headed Mode**: Watch the browser execute actions in real-time
- 🤖 **Agentic LLM**: Uses LangGraph with Azure OpenAI to reason about failures
- 🔧 **Self-Healing**: Automatically fixes broken selectors and scripts
- 📊 **Full Reports**: Generates comprehensive execution reports with screenshots
- 🎯 **Goal Validation**: Uses LLM to verify if the automation achieved its goal

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    LangGraph Agent                          │
│  Orchestrates the healing loop with tools and reasoning     │
└─────────────────────────────────────────────────────────────┘
                            │
                    ┌───────┴───────┐
                    │   Azure GPT-4o │
                    │   (Reasoning)  │
                    └───────┬───────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ execute_script│   │  analyze_dom  │   │ modify_script │
│ (run & report)│   │ (get elements)│   │ (patch code)  │
└───────────────┘   └───────────────┘   └───────────────┘
```

## Installation

```bash
# Navigate to project directory
cd playwright-agent

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/macOS

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

## Configuration

Copy `.env.example` to `.env` and fill in your Azure OpenAI credentials:

```env
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key-here
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Optional settings
MAX_ITERATIONS=10
SLOW_MO_MS=500
HEADLESS=false
```

## Usage

### Basic Usage

```bash
python main.py \
    --script scripts/my_script.py \
    --url "https://example.com" \
    --goal "Login and navigate to the dashboard"
```

### Command Line Options

| Option | Short | Description | Default |
|--------|-------|-------------|---------|
| `--script` | `-s` | Path to Playwright script | Required |
| `--url` | `-u` | Target URL | Required |
| `--goal` | `-g` | Natural language goal | Required |
| `--max-iterations` | `-m` | Max healing attempts | 10 |
| `--headless` | | Run in headless mode | false |
| `--slow-mo` | | Delay between actions (ms) | 500 |

### Script Format

Scripts must define an `async def run(page):` function:

```python
async def run(page):
    """Your Playwright automation script."""
    
    # Click a button
    await page.click('button#submit')
    
    # Fill a form
    await page.fill('input[name="email"]', 'test@example.com')
    
    # Wait for results
    await page.wait_for_selector('.results')
    
    # Extract data
    results = await page.locator('.result-item').all_text_contents()
    
    return results
```

## Examples

### 1. TodoMVC (Stable Test Site)

```bash
python main.py \
    --script examples/todomvc.py \
    --url "https://demo.playwright.dev/todomvc" \
    --goal "Add 3 todo items: Buy groceries, Walk the dog, Learn Playwright"
```

### 2. Test Self-Healing (Broken Selector)

```bash
python main.py \
    --script examples/broken_selector.py \
    --url "https://demo.playwright.dev/todomvc" \
    --goal "Add a todo item called 'Test self-healing'"
```

The agent will:
1. Run the script (which has a broken selector)
2. Detect the failure
3. Analyze the page DOM
4. Find the correct selector
5. Patch the script
6. Re-run successfully

### 3. Search Documentation

```bash
python main.py \
    --script examples/search_docs.py \
    --url "https://playwright.dev" \
    --goal "Search for 'selectors' and find documentation results"
```

## Reports

After each run, a report is generated in `reports/{timestamp}/`:

```
reports/
  2026-01-29_143022/
    report.json          # Full execution history
    original_script.py   # Input script
    final_script.py      # Healed script (if modified)
    screenshots/
      attempt_1_before.png
      attempt_1_after.png
      attempt_2_before.png
      ...
    dom_snapshots/
      attempt_1_error.html
      ...
```

## How It Works

1. **Execute**: Run the Playwright script against the target URL
2. **Validate**: Check if the script completed without errors
3. **Assess Goal**: Use LLM to determine if the goal was achieved
4. **If Failed**:
   - Capture error context (DOM, screenshot, console logs)
   - Agent analyzes the page with `analyze_dom`, `find_elements_by_text`
   - Agent tests potential selectors with `test_selector`
   - Agent patches the script with `modify_script`
5. **Retry**: Execute the patched script
6. **Report**: Generate comprehensive execution report

## Agent Tools

| Tool | Description |
|------|-------------|
| `execute_script` | Run the Playwright script |
| `analyze_page_dom` | Get interactive elements on the page |
| `find_elements_by_text` | Search for elements by text content |
| `test_selector` | Verify if a selector works |
| `get_page_state` | Get current URL, title, visible text |
| `modify_script` | Patch a specific part of the script |
| `validate_script_syntax` | Check script for syntax/safety issues |
| `take_screenshot` | Capture current page state |

## Troubleshooting

### "AZURE_OPENAI_ENDPOINT is required"
Create a `.env` file with your Azure OpenAI credentials.

### Browser doesn't open
Check if `HEADLESS=false` in your `.env` file.

### Script times out
Increase the timeout in `config.py` or use `page.set_default_timeout()` in your script.

### Agent can't fix the script
- Check the report for detailed error history
- The goal might be impossible (e.g., element doesn't exist)
- Try increasing `--max-iterations`

## License

MIT
