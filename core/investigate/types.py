"""Small value types for the agentic loop. No heavy imports, so providers and the engine can
both depend on these without import cycles.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class InvestigationBounds:
    """Hard limits that keep the agentic loop bounded in cost and time (CLAUDE.md §7)."""

    max_iterations: int = 6
    max_tool_calls: int = 10
    max_seconds: float = 30.0


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class AgentStep:
    """One model turn: either a set of tool calls to run, or a final answer."""

    tool_calls: list[ToolCall] = field(default_factory=list)
    final_text: str | None = None


@dataclass
class ToolSpec:
    name: str
    description: str
    input_schema: dict


@dataclass
class ToolExchange:
    call: ToolCall
    result: dict
