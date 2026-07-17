"""Prompt templates for AI-assisted page understanding and decision making.

These templates are registered in the Prompt Engine and rendered with
page data before being sent to the AI Provider.
"""

from prompt.models import PromptTemplate, PromptCategory, PromptVariable, PromptTemplateVersion
from prompt.registry import PromptRegistry


def register_default_templates(registry: PromptRegistry) -> None:
    """Register all default prompt templates."""
    templates = [
        _page_type_template(),
        _field_detection_template(),
        _selector_repair_template(),
        _workflow_decision_template(),
    ]
    for t in templates:
        try:
            registry.register(t)
        except ValueError:
            pass


def _page_type_template() -> PromptTemplate:
    return PromptTemplate(
        template_id="page_type_classification",
        name="页面类型分类",
        category=PromptCategory.PAGE_UNDERSTANDING,
        system_template="You are a web page analyzer. Classify the page type based on the URL and HTML content provided.",
        user_template="""Analyze this web page and determine its type.

URL: {{url}}

Page Title: {{title}}
DOM Size: {{dom_size}} nodes
Has Lists: {{has_lists}}
Link Count: {{link_count}}

Respond with ONE of these page types:
- search_result_list: Search results or product listing
- detail_page: Single item/article detail
- category_list: Category/browse page with multiple items
- rank_list: Ranked list (Top N,排行榜)
- table_data: Tabular data
- feed_stream: Infinite scroll feed
- api_response: JSON API response
- unknown: Cannot determine

Output format: {"page_type": "search_result_list", "confidence": 0.85, "reasoning": "..."}
""",
        variables=[
            PromptVariable(name="url", description="Page URL"),
            PromptVariable(name="title", description="Page title"),
            PromptVariable(name="dom_size", description="Number of DOM nodes"),
            PromptVariable(name="has_lists", description="Whether lists were detected"),
            PromptVariable(name="link_count", description="Number of links found"),
        ],
        version=PromptTemplateVersion(version="1.0.0"),
        description="Classify web page type using AI",
    )


def _field_detection_template() -> PromptTemplate:
    return PromptTemplate(
        template_id="field_detection",
        name="字段检测",
        category=PromptCategory.SELECTOR_GENERATION,
        system_template="You are a data extraction specialist. Identify where the requested fields are located in the HTML.",
        user_template="""Find the CSS selectors for the requested fields on this page.

URL: {{url}}
Requested Fields: {{fields}}

Page HTML structure summary:
- Title tag: {{page_title}}
- H1 tags: {{h1_count}}
- Total links: {{link_count}}
- List items: {{list_count}}

For each requested field, provide:
1. The most likely CSS selector
2. A confidence score (0.0-1.0)
3. Whether the value appears to be text, number, price, image

Output format: {"fields": [{"name": "标题", "selector": "h1.product-title", "type": "text", "confidence": 0.92}]}
""",
        variables=[
            PromptVariable(name="url"),
            PromptVariable(name="fields"),
            PromptVariable(name="page_title"),
            PromptVariable(name="h1_count"),
            PromptVariable(name="link_count"),
            PromptVariable(name="list_count"),
        ],
        version=PromptTemplateVersion(version="1.0.0"),
        description="Detect field selectors using AI",
    )


def _selector_repair_template() -> PromptTemplate:
    return PromptTemplate(
        template_id="selector_repair",
        name="选择器修复",
        category=PromptCategory.SELECTOR_REPAIR,
        system_template="You are a CSS selector expert. Fix broken selectors by analyzing the HTML context.",
        user_template="""A CSS selector failed to extract data. Please suggest a fix.

Field Name: {{field_name}}
Failed Selector: {{failed_selector}}
Error: {{error}}
Page URL: {{url}}

HTML Context (around where the data should be):
{{html_context}}

Output format: {"suggested_selector": "div.new-selector", "confidence": 0.85, "reason": "..."}
""",
        variables=[
            PromptVariable(name="field_name"),
            PromptVariable(name="failed_selector"),
            PromptVariable(name="error"),
            PromptVariable(name="url"),
            PromptVariable(name="html_context"),
        ],
        version=PromptTemplateVersion(version="1.0.0"),
        description="Fix broken CSS selectors using AI",
    )


def _workflow_decision_template() -> PromptTemplate:
    return PromptTemplate(
        template_id="workflow_decision",
        name="工作流决策",
        category=PromptCategory.WORKFLOW_DECISION,
        system_template="You are a workflow orchestrator. Decide the next action based on current state and results.",
        user_template="""Decide the next action for this workflow.

Current State: {{current_state}}
Site: {{site_name}}
Page Type: {{page_type}}
Fields Detected: {{field_count}}/{{requested_fields}}
Fields with Selectors: {{selector_count}}
Error: {{error}}

Available actions:
- retry: Retry the current step
- reanalyze: Re-analyze the page
- continue: Continue to next step
- ask_user: Ask the user for help
- stop: Stop the workflow

Output format: {"action": "continue", "reason": "...", "next_step": "preview"}
""",
        variables=[
            PromptVariable(name="current_state"),
            PromptVariable(name="site_name"),
            PromptVariable(name="page_type"),
            PromptVariable(name="field_count"),
            PromptVariable(name="requested_fields"),
            PromptVariable(name="selector_count"),
            PromptVariable(name="error"),
        ],
        version=PromptTemplateVersion(version="1.0.0"),
        description="AI-assisted workflow decision making",
    )
