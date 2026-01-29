# Feature: POC for Web Scraping (a.k.a. Task Master)
## Description: 
# Taskmaster Platform Constitution  

## Purpose  

This document establishes the foundational principles and standards for the Taskmaster Platform (Lien 2.0 Web Scraping). All team members and AI assistants must adhere to these guidelines to ensure consistent, high-quality, maintainable, and performant code. 

**Taskmaster Vision**: An AI-powered web automation agent designed to be resilient against modern, dynamic web architecture. Unlike brittle RPA solutions, Taskmaster uses "Semantic Fingerprinting" and "One-Shot Learning" to replicate human tasks indefinitely, adapting to DOM changes via a Heuristic Scoring Engine and LLM fallback. **(Heuristics Engine out of scope for POC)**

--- 

## 0. TASKMASTER-SPECIFIC PRINCIPLES

### 0.1 Core Automation Philosophy

- **Resilience Over Rigidity**: Adapt to change; do not break on it.
- **Semantic Understanding**: Focus on the "what" and "why" (intent), not just "where" and "how" (selectors).
- **Graceful Degradation (Out of Scope for POC)**: Fall back through progressively more general strategies (Exact -> Semantic -> Structural -> Visual -> LLM).
- **Human-in-the-Loop**: Empower Search Fulfillment Operations Users to review and manage the automation lifecycle.
- **Ethical Automation**: Prioritize human-like interaction speeds over raw performance to reduce detection risk and server load.

### 0.2 Hierarchical Orchestration Model  

- **Four-Level Hierarchy**:

  1. **Task**: Single recorded workflow targeting one website.
  2. **Task Set (out of scope)**: Configuration of a single Task with multiple parameter variants.
  3. **Mission (out of scope)**: Collection of Task Sets for a single search type across multiple websites.
  4. **Search Request (out of scope)**: Client-facing request mapping to a Mission.

- **Separation of Concerns**: Tasks define actions; Task Sets define input variations; Missions define search scope; Search Requests define client needs.  

### 0.3 Semantic Fingerprinting & Heuristic Scoring  

- **Multi-Dimensional Identification**: Never rely on a single selector. Use Semantic, Visual, Structural, and Text attributes.
- **Heuristic Scoring (out of scope)**: Calculate confidence scores (0-100) based on weighted strategies (Exact Match > Semantic > Structural > Text > Visual).
- **LLM Fallback**: Trigger LLM analysis only when heuristic scoring falls below configurable thresholds.
- **Self-Healing**: Automatically update fingerprints based on successful fallbacks or human corrections.  

### 0.4 Recording & One-Shot Learning  

- **Rich Context Capture**: Record intent, semantic fingerprints, pre-conditions, and post-conditions, not just coordinates.
- **One-Shot Learning**: System learns from a single human demonstration.
- **Parameterization**: Automatically identify and parameterize variable data (names, dates, IDs) during recording. 

### 0.5 Task Sets & Variant Parameters  (out of scope for POC)

- **Input Variation (out of scope)**: Task Sets define how a Task is reused with different inputs (Variant Parameters).
- **Generation Strategies (out of scope)**: Support Explicit Lists, Ranges, and Natural Language Rules (e.g., "Generate nicknames for 'William'").
- **LLM-Assisted Generation (out of scope)**: Use nano-models via FAB framework to generate variants from natural language rules.
- **Execution Limits (out of scope)**: Enforce hard limits (e.g., 50 executions) to prevent Cartesian product explosions.

### 0.6 Missions & Search Requests   (out of scope for POC)

- **Mission Scope (out of scope)**: A Mission targets exactly one document/evidence type across 1-N websites (Task Sets).
- **Client Abstraction (out of scope)**: Clients interact only with Search Requests; orchestration details are hidden.
- **API Design**:
  - **Discovery**: `GET /types` lists available searches.
  - **Submission**: `POST /requests` queues searches asynchronously.
  - **Status**: `GET /requests/{id}` provides aggregated status (Queued -> In Progress -> Completed/Failed).
  - **Idempotency**: Support client-provided request IDs.

 ### 0.7 Queue Management & Execution Modes  

- **Three-Queue System**:

  1. **Learning**: New or broken tasks; high human involvement; headed mode.
  2. **Headed (out of scope)**: Validation phase; human observation; headed mode. Instead of observable headed, the POC will record via screeshots before and after every interaction to be reviewed before allowing automation

  3. **Headless**: Stable production; autonomous; headless mode.
- **Progression**:
  - **Promotion**: Explicit HUMAN approval required (Learning -> Headed/recorded -> Headless).
  - **Demotion**: Automatic on failure (Headless -> Headed/recorded).
- **Routing**: Search Requests are routed to queues based on the status of their constituent Tasks.  

### 0.8 LLM & AI Integration  

- **FAB Framework**: All AI interactions must go through the WK FAB Agent framework.
- **Centralized Management**: Prompts and model settings are managed centrally, not hardcoded in the platform.
- **Cost Optimization**: Prefer nano/small models for variant generation. Cache LLM responses where possible.
- **Privacy**: Do not send PII to LLMs unless strictly necessary and compliant with data policies.  

### 0.9 Web Interaction Patterns  

- **Resilient Automation**: Use Playwright with smart waits based on semantic states, not fixed timeouts.
- **Dynamic Content**: Handle SPAs, Shadow DOM, iframes, and lazy loading natively.
- **Anti-Bot Handling**: Mimic human behavior. Pause for human intervention on CAPTCHAs if configured.  

---  

## 1. CODE QUALITY PRINCIPLES  

### 1.1 Architecture & Design   

- **Clean Architecture**:
  - `00-Common`: Shared utilities.
  - `01-Domain`: Core entities and logic (No external deps).
  - `02-Infra`: Data access, external integrations (Playwright, Storage).
  - `03-App`: Business orchestration (Scoring, Missions).
  - `04-Services`: API and Service hosts.
  - `05-User Interface`: Frontend applications.
- **Dependency Rule**: Dependencies flow inward (UI -> Services -> App -> Domain).
- **Interface-First**: Define contracts in `*.Api` projects before implementation.  

### 1.2 Coding Standards  

- **Framework**: .NET 10.0.
- **Naming**: PascalCase for public members; camelCase for private fields (`_field`).
- **Organization**: One class per file. Group by feature.
- **Formatting**: 4-space indentation, Allman style braces.  

### 1.3 Error Handling

- **Custom Exceptions**: Use domain-specific exceptions (e.g., `FingerprintMatchFailedException`).
- **Contextual Logging**: Log DOM snapshots and confidence scores on failure.
- **Retry Logic**: Implement exponential backoff for transient web failures.
  
---  

## 2. TESTING STANDARDS  

### 2.1 Strategy  

- **Coverage**: Target >80% business logic coverage.
- **Tooling**: xUnit, Moq/NSubstitute, FluentAssertions, Playwright Test.  

### 2.2 Scope  

- **Unit**: Isolate logic (Scoring, Parsing). Mock all I/O.
- **Integration**: Test component interaction (Browser automation, DB).
- **Taskmaster-Specific**: Validate fingerprint matching against varied DOM fixtures.  

---  

## 3. USER EXPERIENCE CONSISTENCY  

### 3.1 Principles  

- **Accessibility**: WCAG 2.1 AA.
- **Architect Experience**: Non-intrusive recording with visual feedback.
- **Feedback**: Real-time confidence indicators and execution timelines.  

---  

## 4. PERFORMANCE REQUIREMENTS  

### 4.1 Targets  

- **API**: <200ms read, <500ms write (95th percentile).
- **Automation**: <100ms fingerprint match, <50ms recording overhead.
- **Page Load**: <2s initial, <1s subsequent.  

### 4.2 Optimization 

- **Database**: Index queries, avoid N+1.
- **Memory**: Dispose browser instances immediately. Stream large artifacts.
- **Caching**: Cache fingerprints and LLM responses.  

---  

## 5. SECURITY STANDARDS  

### 5.1 Data Protection  

- **Encryption**: TLS in transit, encryption at rest.
- **Secrets**: Use Key Vault/User Secrets. Never commit credentials.
- **Sanitization**: Sanitize all inputs.  

### 5.2 Web Security  

- **Compliance**: Respect robots.txt and ToS.
- **Credential Management**: Encrypt stored site credentials. 

--- 

## 6. VERSION CONTROL  

- **Flow**: Git Flow or Trunk-based.
- **Review**: PRs require approval. Verify Spec Coherence.  

---  

## 7. PROJECT GUIDELINES  

- **Configuration**: `appsettings.json` for environment settings.
- **Logging**: Structured logging (Serilog). Log levels: Trace (DOM), Info (Flow), Error (Exceptions).  

---  

## 8. CONTINUOUS IMPROVEMENT  

- **Metrics**: Track Task Success Rate, Fallback Frequency, and Adaptation Success.
- **Refactoring**: Regularly address technical debt, specifically brittle fingerprints.  

---  

## 9. DATA & AI ETHICS  

- **Responsible AI**: Transparent usage, privacy-first.
- **Model Governance**: No direct model integration; use FAB framework.  

---  

## 10. ENFORCEMENT  

- **Spec Coherence**: All code must align with this Constitution and Specifications (Score >95%).
- **Review**: Automated and manual reviews must verify adherence of the implementation to the 


# Backlog item 1. TASK DEFINITION & MANAGEMENT UI


## Description:
## 1. TASK DEFINITION & MANAGEMENT UI

  

### 1.1 Purpose

  

Provide a structured frontend interface for Search Fulfillment Operations users to create, configure, and manage automation Tasks that gather specific intelligence from target websites.

  

### 1.2 Functional Requirements

  

#### 1.2.1 Task Creation  

**Requirement**: Users must be able to create new Tasks with essential metadata.  

**User Story/PBI**: As a Search Fulfillment user, I want to create a new Task so that I can organize my automation work by intelligence type and target site.  

**Validation Rules**:  

- Task Name must be unique across the user's workspace
- Target Site URL must be a valid, accessible URL
- Intel Type must be from predefined list (configurable)
- Task Description must not exceed 2000 characters (if provided)  

#### 1.2.2 Intel Type Configuration  

**Requirement**: System must support configurable intelligence types.  

**Default Intel Types**:  

- Tax Liens
- Judgment Liens
- Bankruptcy Records
- Property Records
- Court Documents

**Data Model**:  

```csharp
public class IntelType
{
    public Guid Id { get; set; }
    public string Name { get; set; }
    public string Description { get; set; }
    public string Category { get; set; }
    public bool IsActive { get; set; }
    public DateTime CreatedAt { get; set; }
}

```

  

#### 1.2.3 Global Parameters Definition  

**Requirement**: Users must define 1-N Global Parameters (variables) that the Task requires.  

**User Story**: As an Search Fulfillment user, I want to define parameters for my Task so that I can run it with different inputs each time.  

**Parameter Types**:  

1. **Single Value Parameters**: Simple variables (e.g., "Parcel ID", "Date Range")
2. **Variant Parameters**: Parameters that trigger task fan-out (run multiple instances)
3. **Static Values**: Hard-coded values that never change
 
**Data Model**:  

```csharp

public class TaskParameter
{
    public Guid Id { get; set; }
    public Guid TaskId { get; set; }
    public string Name { get; set; }
    public ParameterType Type { get; set; } // Single, Variant, Static
    public DataType DataType { get; set; }
    public string DefaultValue { get; set; }
    public string Description { get; set; }
    public string ValidationPattern { get; set; }
    public int DisplayOrder { get; set; }
    public bool IsRequired { get; set; }
}

  

public enum ParameterType
{
    Single,      // Run once with this value
    Variant,     // Fan out - run multiple times
    Static       // Hard-coded, never changes
}

  

public enum DataType
{
    Text,
    Number,
    Date,
    Boolean,
    Dropdown,
    File
}

```

  

#### 1.2.4 Initial URL Capture

  

**Requirement**: System must capture and preserve the Initial URL as the immutable starting point.

  

**Rationale**: The Initial URL serves as the canonical entry point for all future task executions, ensuring consistency and enabling proper replay. 

#### 1.2.5 Task Management Features

**Requirement**: Users must be able to view, edit, archive, and delete Tasks.
  

**UI Components**:  

- `TaskList` - Grid/table view of all tasks
- `TaskCard` - Summary card for individual task
- `TaskEditor` - Form for creating/editing tasks
- `ParameterManager` - Component for managing task parameters
- `IntelTypeSelector` - Dropdown with searchable intel types  

---

## A/C:

**1.2.1 Task Creation**

*   [ ] User can create a Task with the following required fields:

*   Task Name (string, 1-200 characters, unique)
*   Target Site URL (valid URL format, HTTPS preferred)
*   Intel Type (dropdown selection from configured types)

*   [ ] Initial URL is automatically captured as the immutable starting point
*   [ ] System generates unique Task ID (GUID)
*   [ ] Task creation timestamp is automatically recorded
*   [ ] User receives confirmation with Task ID upon successful creation
*   [ ] Users can specify a Task Description (optional, string, up to 2000 characters)

**Validation Rules**:

*   Task Name must be unique across the user's workspace
*   Target Site URL must be a valid, accessible URL
*   Intel Type must be from predefined list (configurable)
*   Task Description must not exceed 2000 characters (if provided)

  

**1.2.3 Global Parameters Definition**

*   [ ] User can add multiple parameters to a Task
*   [ ] Each parameter must have:

*   Parameter Name (required, unique within task)
*   Parameter Type (Single/Variant/Static)
*   Data Type (Text/Number/Date/Boolean/Dropdown)
*   Default Value (optional)
*   Description (optional)
*   Validation Rules (optional: regex, min/max, required)

*   [ ] Variant Parameters are clearly marked with visual indicator
*   [ ] System validates parameter names are valid identifiers

  

**1.2.4 Initial URL Capture**  

*   [ ] Initial URL is captured when user begins recording
*   [ ] Initial URL is stored with full query parameters and fragments
*   [ ] Initial URL cannot be modified after recording begins
*   [ ] System warns user if target site redirects during initial navigation
*   [ ] User can view Initial URL in Task details
*     
    

**1.2.5 Task Management Features**  

*   [ ] User can view list of all Tasks with filtering/sorting
*   [ ] User can search Tasks by name, URL, or intel type
*   [ ] User can edit Task metadata (name, description, parameters)
*   [ ] User can archive Tasks (soft delete)
*   [ ] User can permanently delete archived Tasks
*   [ ] User can duplicate Tasks (create copy with new name)
*   [ ] User can export Task definitions (JSON format)
*   [ ] User can import Task definitions


# Backlog item 2. THE "SYMBIOTE" RECORDER (Browser Extension - JS Injection)

## Description:
## 2. THE "SYMBIOTE" RECORDER (BROWSER INJECTION)  

### 2.1 Purpose 

Capture rich semantic context during the training phase to enable resilient replay, going far beyond simple coordinate or selector-based recording.  

### 2.2 Architecture Decision  

**Approach**: Browser extension with content script injection  

**Rationale**: 

- Full access to page DOM and events
- Can intercept user interactions before they reach the page
- Can modify page behavior (pause/grey out for prompts) **(out of scope for POC)**
- Cross-browser support (Chrome, Edge, Firefox)  **(out of scope for POC)**
- Can communicate with backend via extension messaging  

### 2.3 Functional Requirements  

#### 2.3.1 Installation & Activation  

**Requirement**: User must be able to easily install and activate the Symbiote.  

  

#### 2.3.2 Semantic Fingerprint Capture  

**Requirement**: For every user interaction, capture comprehensive semantic fingerprint.  

**User Story**: As the Symbiote, I must record rich semantic context for every element the Search Fulfillment user interacts with, so that the replay engine can relocate elements even after DOM changes.  

**Fingerprint Components**  

1. **Identity Attributes**:
   - Element Tag Name
   - ID attribute (if present)
   - Name attribute (if present)
   - Class list
   - Data attributes (data-*)  

2. **Semantic Attributes**:
   - ARIA label
   - ARIA role
   - ARIA describedby
   - Title attribute
   - Placeholder text
   - Alt text (for images)  

3. **Text Content**:
   - Inner text (trimmed, normalized)
   - Text content of children
   - Text length and patterns  

4. **Visual Hierarchy (out of scope for POC - IF LLM fallback works without)**:
   - Computed position (x, y, width, height)
   - Z-index
   - Visibility state
   - Display type
   - Position relative to viewport  

5. **Structural Context**:
   - Parent element fingerprint (recursive up to 3 levels)
   - Sibling elements (previous/next with text)
   - Child count and types
   - DOM path (simplified, non-brittle)
   - Distance to landmark elements (header, nav, main, footer)  

6. **Accessibility Tree  (out of scope for POC - IF LLM fallback works without)**:
   - Computed role
   - Accessible name
   - Accessible description
   - Keyboard focusable
   - Tab index  

7. **Form Specifics  (out of scope for POC - IF LLM fallback works without)** (if applicable):
   - Input type
   - Current value
   - Required state
   - Disabled state
   - Valid options (for select/radio/checkbox)  

**Data Model**:  

```csharp

public class SemanticFingerprint
{
    public Guid Id { get; set; }
    // Identity
    public string TagName { get; set; }
    public string ElementId { get; set; }
    public string ElementName { get; set; }
    public List<string> Classes { get; set; }
    public Dictionary<string, string> DataAttributes { get; set; }
    // Semantics
    public string AriaLabel { get; set; }
    public string AriaRole { get; set; }
    public string AriaDescribedBy { get; set; }
    public string Title { get; set; }
    public string Placeholder { get; set; }
    public string AltText { get; set; }

    // Content
    public string InnerText { get; set; }
    public int TextLength { get; set; }
    public List<string> TextPatterns { get; set; }

    // Visual
    public BoundingBox Position { get; set; }
    public int ZIndex { get; set; }
    public bool IsVisible { get; set; }
    public string DisplayType { get; set; }

    // Structure
    public SemanticFingerprint Parent { get; set; }
    public List<SimplifiedElement> Siblings { get; set; }
    public int ChildCount { get; set; }
    public List<string> ChildTypes { get; set; }
    public string SimplifiedPath { get; set; }

    // Accessibility
    public string ComputedRole { get; set; }
    public string AccessibleName { get; set; }
    public string AccessibleDescription { get; set; }
    public bool IsKeyboardFocusable { get; set; }
    public int TabIndex { get; set; }

    // Form Context

    public string InputType { get; set; }
    public string CurrentValue { get; set; }
    public bool IsRequired { get; set; }
    public bool IsDisabled { get; set; }
    public List<string> ValidOptions { get; set; }

    // Metadata
    public DateTime CapturedAt { get; set; }
    public string PageUrl { get; set; }
    public string PageTitle { get; set; }
}

  

public class BoundingBox
{
    public double X { get; set; }
    public double Y { get; set; }
    public double Width { get; set; }
    public double Height { get; set; }
}  

public class SimplifiedElement
{
    public string TagName { get; set; }
    public string Text { get; set; }
    public string Role { get; set; }
}

```

 
#### 2.3.3 Action Recording  

**Requirement**: Record user actions with full context and intent.  

**Supported Actions**:  

1. **Click** - Single click on element
2. **Double Click** - Double click on element
3. **Right Click** - Context menu trigger
4. **Type** - Text input (with dynamic input handling)
5. **Select** - Dropdown/combobox selection
6. **Check/Uncheck** - Checkbox state change
7. **Radio Select** - Radio button selection
8. **Hover** - Mouse hover (for tooltip/menu triggers)
9. **Scroll** - Scroll to element or position
10. **Navigate** - URL change (browser navigation)
11. **Wait** - Explicit wait for condition
12. **Extract** - Data extraction point
13. **Screenshot** - Capture visual evidence
14. **Download** - File download trigger
15. **Upload** - File upload  

**Data Model**:  

```csharp

public class RecordedAction
{
    public Guid Id { get; set; }
    public Guid TaskId { get; set; }
    public int SequenceNumber { get; set; }
    public ActionType Type { get; set; }
    public SemanticFingerprint TargetFingerprint { get; set; }
    public string ActionIntent { get; set; } // Human-readable description
    public Dictionary<string, object> Parameters { get; set; }
    public List<Precondition> Preconditions { get; set; }
    public List<Postcondition> Postconditions { get; set; }
    public string ScreenshotPath { get; set; }
    public DateTime RecordedAt { get; set; }
    public TimeSpan TimeSincePreviousAction { get; set; }
}

  

public enum ActionType
{
    Click,
    DoubleClick,
    RightClick,
    Type,
    Select,
    Check,
    Uncheck,
    RadioSelect,
    Hover,
    Scroll,
    Navigate,
    Wait,
    Extract,
    Screenshot,
    Download,
    Upload
}

public class Precondition
{
    public ConditionType Type { get; set; }
    public string Description { get; set; }
    public Dictionary<string, object> Parameters { get; set; }
}  

public class Postcondition
{
    public ConditionType Type { get; set; }
    public string Description { get; set; }
    public Dictionary<string, object> Parameters { get; set; }
    public bool IsRequired { get; set; } // True = task fails if not met
} 

public enum ConditionType
{
    ElementVisible,
    ElementEnabled,
    ElementHasText,
    ElementHasValue,
    PageUrlChanged,
    PageTitleContains,
    NetworkIdle,
    TimeElapsed
}

```

---

## A/C:
****2.3.1 Installation & Activation****:

*   [ ] Browser extension available for Chrome, Edge, Firefox
*   [ ] Extension icon appears in browser toolbar
*   [ ] User can start/stop recording from extension popup
*   [ ] Extension communicates with Taskmaster backend (authenticated)
*   [ ] Visual indicator shows recording state (icon color change)

****2.3.2 Semantic Fingerprint Capture****:

*   [ ] All fingerprint components are captured for interactive elements
*   [ ] Fingerprint capture completes in <50ms (per Constitution 4.1)
*   [ ] Non-interactive elements are captured with reduced detail
*   [ ] Fingerprints are normalized (whitespace trimmed, case normalized)
*   [ ] System handles Shadow DOM elements
*   [ ] System handles elements in iframes
*   [ ] Fingerprints are serialized to JSON for storage
*   [ ] User can view captured fingerprint in developer mode

****2.3.3 Action Recording****:

*   [ ] All user actions are captured with <50ms latency
*   [ ] Each action includes before/after screenshot (configurable, always on in monitoring queue)
*   [ ] Action intent is auto-generated and editable
*   [ ] User can annotate actions with custom descriptions
*   [ ] System detects and records navigation events
*   [ ] System detects and records AJAX/fetch requests
*   [ ] Actions are displayed in real-time recording timeline
*   [ ] User can delete/edit recorded actions
*   [ ] System groups related actions (e.g., form filling)



# Backlog item 3. DYNAMIC INPUT INTERCEPTION ("PAUSE & ASK" WORKFLOW)

## 3. DYNAMIC INPUT INTERCEPTION ("PAUSE & ASK" WORKFLOW)

## Descritpion:

### 3.1 Purpose

  

Distinguish between static inputs (always the same) and dynamic parameters (varies per execution) through interactive prompting during training.

  

### 3.2 Functional Requirements

  

#### 3.2.1 Trigger Mechanism

  

**Requirement**: Intercept user input and pause for classification.

  

**Trigger Events**:

  

- `input` event on text fields

- `change` event on select/radio/checkbox

- `paste` event

- After user finishes typing (500ms debounce)

 #### 3.2.2 Text Input Classification  

**Requirement**: When user types text, ask if it's dynamic.  

**Prompt UI**:  

```
┌─────────────────────────────────────────────────┐
│ Input Detected                                  │
├─────────────────────────────────────────────────┤
│ You entered: "12345-ABC"                        │
│                                                 │
│ Is this input dynamic?                          │
│                                                 │
│ [○] No, always use this value (Static)          │
│ [●] Yes, this changes each run (Dynamic)        │
│                                                 │
│ ┌─────────────────────────────────────────┐     │
│ │ Parameter Name: Parcel_ID               │     │
│ └─────────────────────────────────────────┘     │
│                                                 │
│ [○] Single Value (one run)                      │
│ [●] Variant Parameter (fan-out multiple runs)   │
│                                                 │
│         [Cancel]  [Confirm]                     │
└─────────────────────────────────────────────────┘

```  

**Data Model**:
  

```csharp

public class InputClassification
{
    public Guid Id { get; set; }
    public Guid ActionId { get; set; }
    public bool IsDynamic { get; set; }
    public string ParameterName { get; set; }
    public bool IsVariant { get; set; }
    public string StaticValue { get; set; }
    public string SampleValue { get; set; }
}

```
 

#### 3.2.3 Dropdown/Select Classification  

**Requirement**: When user selects dropdown option, ask if it's dynamic and capture all valid options.  

**Prompt UI**:

```
┌─────────────────────────────────────────────────┐
│ Dropdown Selection Detected                     │
├─────────────────────────────────────────────────┤
│ You selected: "Residential"                     │
│                                                 │
│ Is this selection dynamic?                      │
│                                                 │
│ [○] No, always select "Residential" (Static)    │
│ [●] Yes, selection varies per run (Dynamic)     │
│                                                 │
│ ┌─────────────────────────────────────────┐     │
│ │ Parameter Name: Property_Type           │     │
│ └─────────────────────────────────────────┘     │
│                                                 │
│ Available Options (captured from DOM):          │
│ ✓ Residential                                   │
│ ✓ Commercial                                    │
│ ✓ Industrial                                    │
│ ✓ Agricultural                                  │
│                                                 │
│ [○] Single Value                                │
│ [●] Variant Parameter (run for each option)     │
│                                                 │
│         [Cancel]  [Confirm]                     │
└─────────────────────────────────────────────────┘

```  


**Data Model**:

  

```csharp

public class SelectOptions
{
    public Guid Id { get; set; }
    public Guid ActionId { get; set; }
    public List<SelectOption> Options { get; set; }
    public string ParameterName { get; set; }
    public bool IsVariant { get; set; }
}
 

public class SelectOption
{
    public string Value { get; set; }
    public string DisplayText { get; set; }
    public string Group { get; set; } // For optgroup
    public bool IsDisabled { get; set; }
}

```  

#### 3.2.4 Checkbox Classification  

**Requirement**: When user checks checkboxes, ask if dynamic and capture all options.  

**Prompt UI**:  

```

┌─────────────────────────────────────────────────┐
│ Checkbox Selection Detected                     │
├─────────────────────────────────────────────────┤
│ You checked: ["Online Records", "Archives"]     │
│                                                 │
│ Is this selection dynamic?                      │
│                                                 │
│ [○] No, always check these items (Static)       │
│ [●] Yes, selection varies per run (Dynamic)     │
│                                                 │
│ ┌─────────────────────────────────────────┐     │
│ │ Parameter Name: Search_Locations        │     │
│ └─────────────────────────────────────────┘     │
│                                                 │
│ Available Checkboxes (captured from site):      │
│ ☑ Online Records                               │
│ ☑ Archives                                     │
│ ☐ Microfilm                                    │
│ ☐ Storage                                      │
│                                                 │
│ During replay, accept:                          │
│ [●] Any combination of these options            │
│ [○] Only the selected combination               │
│ [○] Variant (run for all combinations)          │
│                                                 │
│         [Cancel]  [Confirm]                     │
└─────────────────────────────────────────────────┘

```

**Data Model**:
  

```csharp

public class CheckboxOptions
{
    public Guid Id { get; set; }
    public Guid ActionId { get; set; }
    public List<CheckboxOption> Options { get; set; }
    public string ParameterName { get; set; }
    public bool IsVariant { get; set; }
    public CheckboxMode Mode { get; set; }
}

  

public class CheckboxOption
{
    public string Value { get; set; }
    public string Label { get; set; }
    public bool IsChecked { get; set; }
}

  

public enum CheckboxMode
{
    AnyCombination,    // Accept any subset
    ExactCombination,  // Only accept the recorded combination
    Variant           // Generate all combinations
}

```  

#### 3.2.5 Parameter Registry Synchronization  

**Requirement**: Dynamically created parameters must sync with Task definition.  

---

## A/C:

3.2.1 Trigger Mechanism:

[ ] System detects input events on form controls
[ ] Browser UI dims/greys out (modal overlay)
[ ] User cannot interact with page until prompt is answered
[ ] Prompt appears centered on screen
[ ] User can cancel prompt (treats as static input)

3.2.2 Text Input Classification:

[ ] User can mark input as Static (no parameter created)
[ ] User can mark input as Dynamic Single Value
[ ] User can mark input as Dynamic Variant (fan-out)
[ ] Parameter name is auto-suggested from field label/placeholder
[ ] User can edit parameter name
[ ] System validates parameter name (no duplicates, valid identifier)
[ ] If Variant, system marks parameter for fan-out execution
[ ] Entered value becomes parameter placeholder in replay script

3.2.3 Dropdown/Select Classification:

[ ] System captures all <option> values from <select> element
[ ] System captures all radio button options from parent group
[ ] Options are stored with value and display text
[ ] User can see all available options in prompt
[ ] If Variant, task will execute once for each valid option
[ ] During replay, system validates provided value is in valid options
[ ] System handles optgroup hierarchies
[ ] System detects dynamically loaded dropdown options (AJAX)
3.2.4 Checkbox Classification:

[ ] System captures all checkboxes in the same group/fieldset
[ ] User can specify "any combination" or "exact combination"
[ ] If Variant, system calculates all valid combinations
[ ] During replay, system accepts array of values to check
[ ] System handles indeterminate checkbox state
[ ] System detects checkbox groups by name attribute or fieldset

3.2.5 Parameter Registry Synchronization:

[ ] When user creates parameter during recording, it's added to Task definition
[ ] Parameters are deduplicated (same name = same parameter)
[ ] User can view all parameters in side panel during recording
[ ] User can edit parameter properties mid-recording
[ ] System maintains parameter order (first encountered = first in list)
[ ] Changes to parameters are reflected in recorded actions


# Backlog item 4. DATA EXTRACTION & ARTIFACT CAPTURE

## Description:
4. DATA EXTRACTION & ARTIFACT CAPTURE

4.1 Purpose

Enable Search Fulfillment users to define what constitutes "success" and capture valuable intelligence and evidence artifacts.

4.2 Functional Requirements

4.2.1 Highlight-to-Extract

Requirement: User can highlight text/tables on screen to mark them for extraction.

User Story: As an Search Fulfillment user, I want to highlight important data on the page so that every replay extracts this information.

Interaction Flow:

User enters "Extraction Mode" (hotkey or button)
User highlights text with mouse selection
System shows prompt: "Save this as task data?"
User provides extraction label: "Property Owner Name"
System captures semantic fingerprint of containing element
System stores sample text for validation
Prompt UI:

┌─────────────────────────────────────────────────┐

│ Data Extraction                                 │

├─────────────────────────────────────────────────┤

│ Selected Text:                                  │

│ "John Smith"                                    │

│                                                 │

│ ┌─────────────────────────────────────────┐     │

│ │ Extraction Label: Property_Owner        │     │

│ └─────────────────────────────────────────┘     │

│                                                 │

│ Extraction Type:                                │

│ [●] Text (single value)                         │

│ [○] Text (list/array)                           │

│ [○] Table (structured data)                     │

│ [○] Number                                      │

│ [○] Date                                        │

│ [○] Currency                                    │

│                                                 │

│ [✓] Store in task output                        │

│ [✓] Validate on replay (warn if different)      │

│                                                 │

│         [Cancel]  [Confirm]                     │

└─────────────────────────────────────────────────┘



Data Model:

public class DataExtraction

{

    public Guid Id { get; set; }

    public Guid TaskId { get; set; }

    public int SequenceNumber { get; set; }

    public string Label { get; set; }

    public ExtractionType Type { get; set; }

    public SemanticFingerprint ContainerFingerprint { get; set; }

    public string SampleValue { get; set; }

    public bool IsRequired { get; set; }

    public string XPathFallback { get; set; }

    public string CssSelectorFallback { get; set; }

    public DateTime RecordedAt { get; set; }

}

 

public enum ExtractionType

{

    Text,

    TextList,

    Table,

    Number,

    Date,

    Currency,

    Boolean,

    Image,

    Link

}

 

public class ExtractedData

{

    public Guid Id { get; set; }

    public Guid TaskRunId { get; set; }

    public Guid ExtractionId { get; set; }

    public string Label { get; set; }

    public object Value { get; set; } // Typed based on ExtractionType

    public int ConfidenceScore { get; set; }

    public DateTime ExtractedAt { get; set; }

}

4.2.2 Table Extraction

Requirement: Support structured extraction of table data.



Example Output:

{

  "extraction_label": "Tax_Liens",

  "extracted_at": "2025-01-15T10:30:00Z",

  "row_count": 5,

  "data": [

    {

      "Parcel_ID": "12345-ABC",

      "Owner": "John Smith",

      "Amount": "$5,000.00",

      "Status": "Active"

    },

    {

      "Parcel_ID": "67890-DEF",

      "Owner": "Jane Doe",

      "Amount": "$3,500.00",

      "Status": "Paid"

    }

  ]

}

4.2.3 Screenshot Capture

Requirement: User can trigger screenshot at any point in the task.

User Story: As an Search Fulfillment User, I need screenshot evidence that data was extracted from context correctly.



Data Model:

public class ArtifactCapture

{

    public Guid Id { get; set; }

    public Guid TaskId { get; set; }

    public int SequenceNumber { get; set; }

    public ArtifactType Type { get; set; }

    public string Label { get; set; }

    public string Description { get; set; }

    public Dictionary<string, string> Metadata { get; set; }

    public DateTime RecordedAt { get; set; }

}

 

public enum ArtifactType

{

    Screenshot,

    FullPageScreenshot,

    PrintToPdf,

    DownloadedFile,

    VideoRecording

}

 

public class TaskArtifact

{

    public Guid Id { get; set; }

    public Guid TaskRunId { get; set; }

    public Guid CaptureId { get; set; }

    public string Label { get; set; }

    public ArtifactType Type { get; set; }

    public string StoragePath { get; set; }

    public long FileSizeBytes { get; set; }

    public string ContentType { get; set; }

    public string Checksum { get; set; }

    public DateTime CapturedAt { get; set; }

}

4.2.4 Print to PDF

Requirement: User can trigger "Print to PDF" during recording.

4.2.5 File Download Capture

Requirement: System detects and captures file downloads.

Data Model:

public class DownloadCapture

{

    public Guid Id { get; set; }

    public Guid ActionId { get; set; }

    public string ExpectedFilename { get; set; }

    public string DownloadUrl { get; set; }

    public int TimeoutSeconds { get; set; }

    public bool IsRequired { get; set; }

}

## A/C:
4.2.1 Highlight-to-Extract:

[ ] User can highlight text using mouse selection
[ ] User can draw box around table for structured extraction
[ ] System captures semantic fingerprint of container element
[ ] System stores sample value for comparison
[ ] User can specify data type (text, number, date, currency, list)
[ ] User can mark extraction as required (replay fails if not found)
[ ] User can mark extraction as optional (replay continues if not found)
[ ] During replay, extracted data is stored in Task Run results
[ ] System supports multiple extractions per page
4.2.2 Table Extraction:

[ ] User can select entire table for extraction
[ ] System identifies table headers automatically
[ ] System extracts all rows and columns
[ ] System handles rowspan/colspan
[ ] System handles nested tables
[ ] Output format is JSON array of objects (headers as keys)
[ ] User can specify row filters (e.g., "only rows where Status = Approved")
[ ] User can specify column selections (extract subset of columns)
4.2.3 Screenshot Capture:

[ ] User can trigger screenshot via button or hotkey (Ctrl+Shift+S)
[ ] Screenshot captures entire viewport
[ ] User can optionally capture full page (scrolling screenshot)
[ ] User provides screenshot label: "Search Results Page"
[ ] Screenshot is saved as PNG with timestamp
[ ] During replay, screenshot is captured at same step
[ ] Screenshots are associated with Task Run
[ ] User can view screenshots in Task Run details
[ ] Screenshots are stored efficiently (compressed, deduplicated)
4.2.4 Print to PDF:

[ ] User can trigger print via button or browser print dialog
[ ] System intercepts print command during recording
[ ] During replay, system programmatically prints page to PDF
[ ] PDF is saved with timestamp and task run ID
[ ] PDF includes all page content (not just viewport)
[ ] User can configure print settings (page size, orientation, margins)
[ ] PDF is associated with Task Run

4.2.5 File Download Capture:

[ ] System detects when user triggers download
[ ] System captures download URL and expected filename
[ ] During replay, system waits for download to complete
[ ] Downloaded file is renamed with task run ID
[ ] File is moved to blob storage (configured provider)
[ ] System validates file was downloaded (exists, non-zero size)
[ ] System can handle multiple downloads in same task
[ ] System supports timeout configuration (max wait time)
[ ] Retention policy is managed by the blob storage provider


# Backlog item 5. THE REPLAY ENGINE & DATA MODEL

## Descritpion:
5. THE REPLAY ENGINE & DATA MODEL
---------------------------------

### 5.1 Purpose

**Execute recorded tasks with different parameters, adapting to website changes using semantic fingerprinting and heuristic scoring.**

### 5.2 Architecture Overview

    ┌─────────────────────────────────────────────────────────────┐
    │                     Replay Orchestrator                     │
    │  - Load Task Definition                                     │
    │  - Validate Parameters                                      │
    │  - Initialize Browser Context                               │
    │  - Execute Action Sequence                                  │
    │  - Collect Artifacts & Data                                 │
    │  - Generate Execution Report                                │
    └─────────────────────────────────────────────────────────────┘
                                  │
               ┌──────────────────┼──────────────────┐
               ▼                  ▼                  ▼
    ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
    │ Element Matching │ │ Action Executor  │ │ Data Extractor   │
    │ Engine           │ │                  │ │                  |
    │                  │ │ - Click          │ │ - Text           │
    │ - Fingerprint    │ │ - Type           │ │ - Table          │
    │   Matching       │ │ - Select         │ │ - Screenshot     │
    │ - Heuristic      │ │ - Wait           │ │ - Download       │
    │   Scoring        │ │ - Navigate       │ │                  │
    │ - LLM Fallback   │ └──────────────────┘ └──────────────────┘
    └──────────────────┘
               │
               ▼
    ┌──────────────────────────────────────────────────────────────┐
    │                Browser Automation Layer                      │
    │                   (Playwright)                               │
    └──────────────────────────────────────────────────────────────┘
    

### 5.3 Data Model

#### 5.3.1 TaskRun

**Purpose**: Represent a single execution of a Task with specific parameters.

    public class TaskRun
    {
        public Guid Id { get; set; }
        public Guid TaskId { get; set; }
        public Dictionary<string, object> InputParameters { get; set; }
        public TaskRunStatus Status { get; set; }
        public DateTime StartedAt { get; set; }
        public DateTime? CompletedAt { get; set; }
        public TimeSpan? Duration { get; set; }
        public string ExecutingUserId { get; set; }
        public string ExecutingMachineName { get; set; }
        public int TotalSteps { get; set; }
        public int CompletedSteps { get; set; }
        public int FailedSteps { get; set; }
        public List<ExtractedData> ExtractedData { get; set; }
        public List<TaskArtifact> Artifacts { get; set; }
        public List<ExecutionLog> Logs { get; set; }
        public string ErrorMessage { get; set; }
        public string StackTrace { get; set; }
    }
    
    public enum TaskRunStatus
    {
        Queued,
        Running,
        Completed,
        Failed,
        Cancelled
    }
    

#### 5.3.2 ExecutionLog

**Purpose**: Detailed log of each step execution.

    public class ExecutionLog
    {
        public Guid Id { get; set; }
        public Guid TaskRunId { get; set; }
        public int StepNumber { get; set; }
        public Guid ActionId { get; set; }
        public string ActionType { get; set; }
        public string ActionDescription { get; set; }
        public DateTime StartedAt { get; set; }
        public DateTime? CompletedAt { get; set; }
        public TimeSpan? Duration { get; set; }
        public ExecutionStatus Status { get; set; }
        public int MatchingConfidence { get; set; }
        public string MatchingStrategy { get; set; }
        public int RetryCount { get; set; }
        public string ScreenshotPath { get; set; }
        public string ErrorMessage { get; set; }
    }
    
    public enum ExecutionStatus
    {
        Pending,
        Running,
        Success,
        Failed,
        Skipped,
        Retrying
    }
    

### 5.4 Functional Requirements

#### 5.4.1 Task Execution Initiation

**Requirement**: Users must be able to execute tasks with parameters.



**API Endpoint**:

    POST /api/tasks/{taskId}/execute
    {
      "parameters": {
        "Parcel_ID": "12345-ABC",
        "Search_Date": "2025-01-15",
        "Property_Type": "Residential"
      },
      "executeImmediately": true,
      "scheduledFor": null
    }
    
    Response 202 Accepted:
    {
      "taskRunId": "guid",
      "status": "Queued",
      "estimatedStartTime": "2025-01-15T10:00:00Z"
    }
    

#### 5.4.2 Fan-Out Execution (Variant Parameters)

**Requirement**: When task has Variant parameters, execute once for each value combination.

**Example**:

*   Task has Variant parameter "Property_Type" with options: [Residential, Commercial, Industrial]
*   User triggers execution without specifying Property_Type
*   System creates 3 Task Runs, one for each option

**Data Model**:

    public class TaskExecutionGroup
    {
        public Guid Id { get; set; }
        public Guid TaskId { get; set; }
        public List<Guid> TaskRunIds { get; set; }
        public DateTime StartedAt { get; set; }
        public DateTime? CompletedAt { get; set; }
        public int TotalRuns { get; set; }
        public int SuccessfulRuns { get; set; }
        public int FailedRuns { get; set; }
        public ExecutionMode Mode { get; set; }
    }
    
    public enum ExecutionMode
    {
        Sequential,
        Parallel
    }
    

#### 5.4.3 Browser Context Management

**Requirement**: Efficiently manage browser instances during execution.

#### 5.4.4 Element Matching & Heuristic Scoring (OUT OF SCOPE OF POC)

**Requirement**: Locate elements using semantic fingerprinting and confidence scoring.

#### 5.4.5 LLM Fallback Logic

**Requirement**: Use LLM to locate elements using semantic fingerprinting and confidence scoring.

**Prompt Template**:

    Task: Locate an element on a web page based on its semantic fingerprint.
    
    Semantic Fingerprint:
    - Tag: button
    - Text: "Submit Application"
    - ARIA Role: button
    - Parent: form with class "application-form"
    - Relative Position: Bottom-right of form
    
    Current DOM Context:
    <form class="application-form">
      <input type="text" name="name" />
      <input type="email" name="email" />
      <button class="btn-submit">Submit Application</button>
      <button class="btn-cancel">Cancel</button>
    </form>
    
    Question: Which element matches the fingerprint? Provide a CSS selector or XPath.
    
    Response Format:
    {
      "selector": "button.btn-submit",
      "confidence": 95,
      "reasoning": "Matches tag, text, role, and position within form"
    }
    

#### 5.4.6 Action Execution

**Requirement**: Execute recorded actions reliably with proper waits and validation.

**Retry Logic**:

    public class RetryPolicy
    {
        public int MaxRetries { get; set; } = 3;
        public TimeSpan InitialDelay { get; set; } = TimeSpan.FromSeconds(1);
        public double BackoffMultiplier { get; set; } = 2.0;
        public List<Type> RetriableExceptions { get; set; }
    }
    

#### 5.4.7 Data Extraction Execution

**Requirement**: Extract data using semantic fingerprinting.



#### 5.4.8 Artifact Generation

**Requirement**: Generate screenshots, PDFs, and collect downloads.

**Storage Structure**:

    artifacts/
      {taskRunId}/
        screenshots/
          01_initial_page.png
          02_search_results.png
          03_detail_page.png
        pdfs/
          tax_lien_report.pdf
        downloads/
          property_deed.pdf
        metadata.json
    

#### 5.4.9 Execution Reporting

**Requirement**: Generate comprehensive execution report.

**Report Contents**:

*   Task Run ID and Task Name
*   Execution timestamp and duration
*   Input parameters
*   Execution status (success/failure)
*   Step-by-step log with timings and confidence scores
*   Extracted data (structured JSON)
*   Artifact inventory (screenshots, PDFs, downloads)
*   Error details (if failed)
*   Performance metrics

**Report Data Model**:

    public class ExecutionReport
    {
        public Guid TaskRunId { get; set; }
        public string TaskName { get; set; }
        public DateTime ExecutedAt { get; set; }
        public TimeSpan Duration { get; set; }
        public Dictionary<string, object> InputParameters { get; set; }
        public TaskRunStatus Status { get; set; }
        public List<StepReport> Steps { get; set; }
        public Dictionary<string, object> ExtractedData { get; set; }
        public List<ArtifactReference> Artifacts { get; set; }
        public ExecutionMetrics Metrics { get; set; }
        public List<string> Errors { get; set; }
    }


## A/C:
**5.4.1 Task Execution Initiation**:  

*   [ ] User can select a Task to execute  
*   [ ] System displays required parameters  
*   [ ] User provides values for all required parameters  
*   [ ] User can provide values for optional parameters  
*   [ ] System validates parameter types and formats  
*   [ ] For Variant parameters, user can provide multiple values or "all"  
*   [ ] User can schedule task for future execution  
*   [ ] User can execute task immediately  
*   [ ] System generates Task Run ID before execution begins  
*   [ ] User receives confirmation with Task Run ID

**5.4.2 Fan-Out Execution (Variant Parameters)**:

*   [ ] System detects Variant parameters in Task definition
*   [ ] System generates all combinations if multiple Variants exist
*   [ ] Each combination results in separate Task Run
*   [ ] Task Runs are linked (share parent execution group ID)
*   [ ] User can view all related Task Runs together
*   [ ] System executes Task Runs sequentially or in parallel (configurable)
*   [ ] Failure in one Task Run doesn't stop others
*   [ ] User receives summary report of all executions

**5.4.3 Browser Context Management**:

*   [ ] System launches browser in headless mode (configurable)
*   [ ] Browser viewport matches recorded viewport size
*   [ ] Browser user agent matches recorded user agent
*   [ ] System MUST reuse browser instances whenever possible to increase efficiency and reduce memory usage, provided the previous task in that instance has completed. Parallel task executions require separate instances, but sequential executions should reuse instances.
*   [ ] Max concurrent browser instances is configurable.
*   [ ] System properly disposes browser after execution or idle timeout
*   [ ] System supports browser profiles (for authentication persistence)
*   [ ] System handles browser crashes gracefully
*   [ ] System enforces timeout limits (max execution time)
*   [ ] Application-level throttling is limited to simulating "efficient human speed" when navigating; all other compute throttling is handled at the AKS (Kubernetes) level.

**5.4.5 LLM Fallback**:

*   [ ] System triggers LLM when page structure changes
*   [ ] System sends relevant DOM context to LLM (not entire page)
*   [ ] System includes semantic fingerprint in prompt
*   [ ] System includes screenshot if vision model available
*   [ ] LLM returns selector (XPath or CSS) or element description
*   [ ] System validates LLM suggestion before using
*   [ ] System caches LLM responses for identical scenarios
*   [ ] System logs LLM usage (tokens, cost, latency)
*   [ ] Automatically placed in User review queue to approve LLM suggestions

**5.4.6 Action Execution**:

*   [ ] System executes actions in sequence order
*   [ ] System validates preconditions before each action
*   [ ] System waits for element to be actionable (visible, enabled)
*   [ ] System scrolls element into view before interaction
*   [ ] System can capture screenshot before and after action (configurable, off by default)
*   [ ] System validates postconditions after each action
*   [ ] System retries failed actions (configurable retry count)
*   [ ] System uses exponential backoff for retries
*   [ ] System handles navigation timing (wait for page load)
*   [ ] System handles AJAX requests (wait for network idle)


**5.4.7 Data Extraction Execution**:

*   [ ] System locates extraction container using semantic fingerprint
*   [ ] System extracts text/table data based on extraction type
*   [ ] System validates extracted data against sample (if configured)
*   [ ] System formats extracted data according to type (number, date, etc.)
*   [ ] System handles missing data gracefully (required vs optional)
*   [ ] System stores extracted data in Task Run results
*   [ ] System includes confidence score for each extraction

**5.4.8 Artifact Generation**:

*   [ ] Screenshots captured at designated steps
*   [ ] PDFs generated programmatically
*   [ ] Downloads collected and stored with Task Run
*   [ ] All artifacts include timestamp and Task Run ID
*   [ ] Artifacts stored in blob storage
*   [ ] System generates checksum for each artifact
*   [ ] Retention policy managed by storage provider

**5.4.9 Execution Reporting**:

*   [ ] Report generated at end of execution
*   [ ] Report available in JSON and HTML formats
*   [ ] User can download report
*   [ ] Report includes all execution details
*   [ ] Report highlights failures with error messages
*   [ ] Report shows confidence scores for each element match
*   [ ] Report includes links to artifacts
