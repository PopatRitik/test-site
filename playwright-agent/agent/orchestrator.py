"""LangGraph-based Playwright Healing Agent orchestrator."""

import json
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from config import config
from .browser import BrowserManager
from .models import AgentState, ExecutionResult, FullReport, GoalValidation, ScriptModification
from .tools import ALL_TOOLS, set_browser_manager

console = Console()


# ============================================================================
# STATE DEFINITION
# ============================================================================

class GraphState(TypedDict):
    """State for the LangGraph workflow."""
    # Core inputs
    script_path: str
    original_script: str
    current_script: str
    url: str
    goal: str
    
    # Iteration tracking
    iteration: int
    max_iterations: int
    
    # Execution state
    last_execution_result: dict | None
    error_history: list[dict]
    script_modifications: list[dict]
    
    # Goal tracking
    goal_achieved: bool
    final_result: Any
    
    # Report
    report_dir: str
    
    # LangGraph messages (with reducer)
    messages: Annotated[list[BaseMessage], add_messages]


# ============================================================================
# SYSTEM PROMPT
# ============================================================================

SYSTEM_PROMPT = """You are an expert Playwright automation engineer specializing in self-healing web automation scripts.

Your task is to execute a Playwright script against a website and ensure it achieves a specific goal. If the script fails, you must diagnose the problem and fix it.

## Your Capabilities
You have access to these tools:
1. **execute_script** - Run the Playwright script and get results
2. **analyze_page_dom** - Get interactive elements on the page
3. **find_elements_by_text** - Search for elements by their text content
4. **test_selector** - Test if a selector works on the current page
5. **take_screenshot** - Capture page state
6. **get_page_state** - Get current URL, title, and visible text
7. **modify_script** - Change a specific part of the script
8. **validate_script_syntax** - Check script for errors

## Strategy
1. First, execute the script with `execute_script`
2. If successful, check if the goal was achieved based on the visible page state
3. If the script failed:
   - Analyze the error message to understand what went wrong
   - Use `analyze_page_dom` or `find_elements_by_text` to understand the current page
   - Use `test_selector` to validate potential new selectors
   - Use `modify_script` to fix the failing selector
   - Re-execute to verify the fix

## Selector Best Practices
When fixing selectors, prefer these strategies (in order):
1. **ID**: `#element-id`
2. **Aria-label**: `[aria-label="Submit form"]`
3. **Role + text**: `button:has-text("Submit")`
4. **Text content**: `text="Submit"`
5. **Placeholder**: `[placeholder="Enter email"]`

Avoid brittle selectors like `.class-name-123` or complex XPaths.

## Goal Validation
After successful script execution, evaluate if the goal was achieved by examining:
- The visible text on the page
- The page URL/title changes
- Any data extracted by the script

## Important Rules
- Maximum {max_iterations} iterations allowed
- Each modification should be targeted (fix one thing at a time)
- Always validate new selectors with `test_selector` before applying changes
- If you cannot achieve the goal after multiple attempts, report what you tried

Current iteration: {iteration}/{max_iterations}
Goal: {goal}
URL: {url}
"""


# ============================================================================
# AGENT NODE
# ============================================================================

def create_llm():
    """Create the Azure OpenAI LLM instance."""
    return AzureChatOpenAI(
        azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
        api_key=config.AZURE_OPENAI_API_KEY,
        api_version=config.AZURE_OPENAI_API_VERSION,
        deployment_name=config.AZURE_OPENAI_DEPLOYMENT,
        temperature=0,
    )


async def agent_node(state: GraphState) -> dict:
    """The main agent node that decides what to do next."""
    llm = create_llm()
    llm_with_tools = llm.bind_tools(ALL_TOOLS)
    
    # Build system message with current context
    system_message = SystemMessage(content=SYSTEM_PROMPT.format(
        max_iterations=state["max_iterations"],
        iteration=state["iteration"],
        goal=state["goal"],
        url=state["url"],
    ))
    
    # Prepare messages
    messages = [system_message] + state["messages"]
    
    # If this is the first iteration, add the initial prompt
    if state["iteration"] == 1 and len(state["messages"]) == 0:
        initial_prompt = f"""Execute this Playwright script and verify it achieves the goal.

**Goal**: {state["goal"]}
**URL**: {state["url"]}

**Script**:
```python
{state["current_script"]}
```

Start by executing the script with `execute_script`. Then analyze the results."""
        messages.append(HumanMessage(content=initial_prompt))
    
    console.print(f"\n[bold blue]Agent thinking (iteration {state['iteration']})...[/bold blue]")
    
    # Get LLM response
    response = await llm_with_tools.ainvoke(messages)
    
    return {"messages": [response]}


# ============================================================================
# TOOL EXECUTION NODE
# ============================================================================

async def tool_node(state: GraphState) -> dict:
    """Execute tools called by the agent."""
    tools_by_name = {tool.name: tool for tool in ALL_TOOLS}
    
    last_message = state["messages"][-1]
    
    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {}
    
    results = []
    state_updates = {}
    
    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        
        console.print(f"[yellow]Calling tool: {tool_name}[/yellow]")
        
        tool = tools_by_name.get(tool_name)
        if tool:
            # Special handling for execute_script to track state
            if tool_name == "execute_script":
                tool_args["iteration"] = state["iteration"]
            
            try:
                result = await tool.ainvoke(tool_args)
                
                # Track script modifications
                if tool_name == "modify_script" and isinstance(result, dict):
                    if result.get("success") and result.get("modified_script"):
                        state_updates["current_script"] = result["modified_script"]
                        # Track modification history
                        modifications = state.get("script_modifications", []).copy()
                        modifications.append({
                            "explanation": result.get("explanation", ""),
                            "timestamp": datetime.now().isoformat(),
                        })
                        state_updates["script_modifications"] = modifications
                        console.print(f"[green]Script modified: {result.get('explanation', 'No explanation')}[/green]")
                
                # Track execution results
                if tool_name == "execute_script" and isinstance(result, dict):
                    state_updates["last_execution_result"] = result
                    if result.get("status") == "failed" and result.get("error"):
                        errors = state.get("error_history", []).copy()
                        errors.append(result["error"])
                        state_updates["error_history"] = errors
                
                results.append({
                    "tool_call_id": tool_call["id"],
                    "content": json.dumps(result) if isinstance(result, dict) else str(result),
                })
            except Exception as e:
                results.append({
                    "tool_call_id": tool_call["id"],
                    "content": f"Error: {e}",
                })
        else:
            results.append({
                "tool_call_id": tool_call["id"],
                "content": f"Unknown tool: {tool_name}",
            })
    
    # Create tool messages
    from langchain_core.messages import ToolMessage
    tool_messages = [
        ToolMessage(content=r["content"], tool_call_id=r["tool_call_id"])
        for r in results
    ]
    
    # Return both messages and state updates
    return {"messages": tool_messages, **state_updates}


# ============================================================================
# ROUTING
# ============================================================================

def should_continue(state: GraphState) -> Literal["tools", "check_goal", "end"]:
    """Determine what to do next based on the agent's response."""
    messages = state["messages"]
    
    if not messages:
        return "end"
    
    last_message = messages[-1]
    
    # Check iteration limit
    if state["iteration"] >= state["max_iterations"]:
        console.print("[red]Max iterations reached[/red]")
        return "end"
    
    # If goal is achieved, end
    if state.get("goal_achieved"):
        return "end"
    
    # If the agent wants to use tools, go to tools node
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tools"
    
    # If we just executed tools, check if we should continue
    if isinstance(last_message, AIMessage) and not last_message.tool_calls:
        # Agent gave a response without tools - check if goal achieved
        return "check_goal"
    
    # Continue with agent
    return "check_goal"


async def check_goal_node(state: GraphState) -> dict:
    """Check if the goal has been achieved based on agent's assessment."""
    messages = state["messages"]
    
    # Look at the last AI message for goal assessment
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            content = msg.content.lower()
            
            # Check for success indicators
            if any(phrase in content for phrase in [
                "goal achieved",
                "successfully completed",
                "task completed",
                "goal has been achieved",
                "successfully extracted",
                "successfully found",
            ]):
                console.print("[bold green]✓ Goal achieved![/bold green]")
                return {
                    "goal_achieved": True,
                    "iteration": state["iteration"] + 1,
                }
            
            # Check for explicit failure
            if any(phrase in content for phrase in [
                "cannot achieve",
                "unable to complete",
                "failed to achieve",
                "impossible to",
            ]):
                console.print("[bold red]✗ Agent reported failure[/bold red]")
                return {
                    "goal_achieved": False,
                    "iteration": state["iteration"] + 1,
                }
            
            break
    
    # Continue iterating
    return {"iteration": state["iteration"] + 1}


def after_check_goal(state: GraphState) -> Literal["agent", "end"]:
    """Decide whether to continue after checking goal."""
    if state.get("goal_achieved") or state["iteration"] >= state["max_iterations"]:
        return "end"
    return "agent"


# ============================================================================
# GRAPH CONSTRUCTION
# ============================================================================

def create_agent_graph() -> StateGraph:
    """Create the LangGraph workflow."""
    workflow = StateGraph(GraphState)
    
    # Add nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    workflow.add_node("check_goal", check_goal_node)
    
    # Set entry point
    workflow.set_entry_point("agent")
    
    # Add edges
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "check_goal": "check_goal",
            "end": END,
        }
    )
    
    workflow.add_edge("tools", "agent")
    
    workflow.add_conditional_edges(
        "check_goal",
        after_check_goal,
        {
            "agent": "agent",
            "end": END,
        }
    )
    
    return workflow.compile()


# ============================================================================
# MAIN ORCHESTRATOR CLASS
# ============================================================================

class PlaywrightHealingAgent:
    """Main orchestrator for the self-healing Playwright agent."""
    
    def __init__(self):
        self.browser_manager: BrowserManager | None = None
        self.graph = create_agent_graph()
        self.report_dir: Path | None = None
    
    async def run(
        self,
        script_path: Path,
        url: str,
        goal: str,
        max_iterations: int = 10,
    ) -> FullReport:
        """Run the self-healing agent."""
        started_at = datetime.now()
        
        # Create report directory
        self.report_dir = config.REPORTS_DIR / started_at.strftime("%Y-%m-%d_%H%M%S")
        self.report_dir.mkdir(parents=True, exist_ok=True)
        
        # Load script
        script_content = script_path.read_text(encoding="utf-8")
        
        # Save original script to report
        (self.report_dir / "original_script.py").write_text(script_content, encoding="utf-8")
        
        # Initialize browser
        self.browser_manager = BrowserManager(report_dir=self.report_dir)
        set_browser_manager(self.browser_manager)
        
        console.print(Panel.fit(
            f"[bold]Self-Healing Playwright Agent[/bold]\n\n"
            f"[cyan]Goal:[/cyan] {goal}\n"
            f"[cyan]URL:[/cyan] {url}\n"
            f"[cyan]Script:[/cyan] {script_path}\n"
            f"[cyan]Max Iterations:[/cyan] {max_iterations}\n"
            f"[cyan]LangSmith:[/cyan] {'[green]Enabled[/green]' if config.is_langsmith_enabled() else '[dim]Disabled[/dim]'}",
            title="Starting Agent",
        ))
        
        try:
            await self.browser_manager.start()
            
            # Initial state
            initial_state: GraphState = {
                "script_path": str(script_path),
                "original_script": script_content,
                "current_script": script_content,
                "url": url,
                "goal": goal,
                "iteration": 1,
                "max_iterations": max_iterations,
                "last_execution_result": None,
                "error_history": [],
                "script_modifications": [],
                "goal_achieved": False,
                "final_result": None,
                "report_dir": str(self.report_dir),
                "messages": [],
            }
            
            # Run the graph
            console.print("\n[bold]Starting execution...[/bold]\n")
            
            final_state = initial_state.copy()
            async for state_update in self.graph.astream(initial_state):
                # Merge state updates from each node
                for node_name, node_output in state_update.items():
                    if isinstance(node_output, dict):
                        for key, value in node_output.items():
                            if key == "messages":
                                # Messages use a reducer, but we just need to track them
                                pass
                            elif value is not None:
                                final_state[key] = value
            
            completed_at = datetime.now()
            
            # Get the final script (either modified or original)
            final_script = final_state.get("current_script", script_content)
            
            # Build report
            report = FullReport(
                task_id=started_at.strftime("%Y%m%d_%H%M%S"),
                script_path=str(script_path),
                url=url,
                goal=goal,
                started_at=started_at,
                completed_at=completed_at,
                duration_ms=int((completed_at - started_at).total_seconds() * 1000),
                total_iterations=final_state.get("iteration", 1),
                goal_achieved=final_state.get("goal_achieved", False),
                final_result=final_state.get("final_result"),
                original_script=script_content,
                final_script=final_script,
                execution_history=[],
                modifications=final_state.get("script_modifications", []),
                screenshots=list(str(p) for p in self.report_dir.glob("screenshots/*.png")),
                dom_snapshots=list(str(p) for p in self.report_dir.glob("dom_snapshots/*.html")),
            )
            
            # Save report
            report_path = self.report_dir / "report.json"
            report_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
            
            # Save final script
            (self.report_dir / "final_script.py").write_text(
                final_script,
                encoding="utf-8"
            )
            
            # Print summary
            if report.goal_achieved:
                console.print(Panel.fit(
                    f"[bold green]✓ Goal Achieved![/bold green]\n\n"
                    f"Iterations: {report.total_iterations}\n"
                    f"Duration: {report.duration_ms}ms\n"
                    f"Report: {self.report_dir}",
                    title="Success",
                ))
            else:
                console.print(Panel.fit(
                    f"[bold red]✗ Goal Not Achieved[/bold red]\n\n"
                    f"Iterations: {report.total_iterations}\n"
                    f"Duration: {report.duration_ms}ms\n"
                    f"Report: {self.report_dir}",
                    title="Failed",
                ))
            
            return report
            
        finally:
            if self.browser_manager:
                await self.browser_manager.stop()
