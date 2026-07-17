"""
workflow — Workflow Layer

包含：
    - Context System（Phase 2）
    - Workflow Framework（Phase 3）
    - Workflow Registry（Phase 4）
    - Workflow Dispatcher（Phase 4）
"""

from workflow.base import (
    BaseWorkflow,
    WorkflowResult,
    WorkflowState,
    WorkflowStatus,
    WorkflowError,
    WorkflowValidationError,
    WorkflowExecutionError,
    WorkflowCancelledError,
    WorkflowStateTransitionError,
    validate_state_transition,
    _ALLOWED_TRANSITIONS,
)
from workflow.context import (
    ContextID,
    SiteStatus,
    TaskStatus,
    StepStatus,
    FieldConfigStatus,
    PaginationConfig,
    FieldConfig,
    SiteInfo,
    TaskInfo,
    FieldsInfo,
    SiteConfig,
    OutputInfo,
    ContextMetadata,
    WorkflowStep,
    SiteContext,
    ContextManager,
    ContextError,
    ContextNotFoundError,
    ContextValidationError,
)
from workflow.registry import (
    WorkflowRegistry,
    create_default_registry,
)
from workflow.dispatcher import (
    WorkflowDispatcher,
    create_default_dispatcher,
)

__all__ = [
    # Base Workflow
    "BaseWorkflow",
    "WorkflowResult",
    "WorkflowState",
    "WorkflowStatus",
    "WorkflowError",
    "WorkflowValidationError",
    "WorkflowExecutionError",
    "WorkflowCancelledError",
    "WorkflowStateTransitionError",
    "validate_state_transition",
    "_ALLOWED_TRANSITIONS",
    # Context
    "ContextID",
    "SiteStatus",
    "TaskStatus",
    "StepStatus",
    "FieldConfigStatus",
    "PaginationConfig",
    "FieldConfig",
    "SiteInfo",
    "TaskInfo",
    "FieldsInfo",
    "SiteConfig",
    "OutputInfo",
    "ContextMetadata",
    "WorkflowStep",
    "SiteContext",
    "ContextManager",
    "ContextError",
    "ContextNotFoundError",
    "ContextValidationError",
    # Registry
    "WorkflowRegistry",
    "create_default_registry",
    # Dispatcher
    "WorkflowDispatcher",
    "create_default_dispatcher",
]
