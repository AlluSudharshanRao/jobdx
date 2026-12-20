"""Specialists: gather evidence with read-only tools and report cited findings."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from clustermedic.agents.runtime import (
    Deps,
    EvidenceBook,
    StepUsage,
    ask,
    render_findings,
    render_incident,
    render_tool_output,
)
from clustermedic.core.budget import AgentAllowance, BudgetExceeded
from clustermedic.gateway.client import Message
from clustermedic.schemas import AgentName, AgentTurnDraft, Evidence, Finding, RootCause
from clustermedic.tools.toolbox import CallRecord, Toolbox

ToolCall = tuple[str, dict[str, Any]]

TOOLS: dict[AgentName, frozenset[str]] = {
    AgentName.LOG: frozenset({"logs.search", "logs.tail", "logs.lines", "slurm.sacct", "k8s.logs"}),
    AgentName.METRICS: frozenset(
        {
            "prometheus.query_range",
            "prometheus.instant",
            "nvml.energy_window",
            "nvml.throttle_reasons",
            "nvml.xid_events",
        }
    ),
    AgentName.CONFIG: frozenset(
        {
            "slurm.job_script",
            "slurm.node_state",
            "k8s.get_pod",
            "k8s.events",
            "git.read_file",
            "git.diff",
            "env.versions",
        }
    ),
    AgentName.KNOWLEDGE: frozenset({"kb.search"}),
}
TOOLS[AgentName.SINGLE] = frozenset().union(*TOOLS.values())

NOTHING_REPORTED = (
    "You reported no finding that cites a line shown above, and no other agent can read your reasoning. Report "
    "what you found, with the IDs of the lines that show it. If everything looks normal, that is a finding too."
)
NO_MORE_TOOLS = "\n\nNo more tool calls are possible. Set done to true and give your findings."


def opening_calls(agent: AgentName, deps: Deps, hypotheses: list[RootCause]) -> list[ToolCall]:
    """Calls every investigation needs. Making them ourselves saves a model round trip per agent."""
    k8s = deps.incident.source == "k8s" or deps.incident.pod is not None
    log_calls: list[ToolCall] = [("logs.tail", {"n": 40})]
    metric_calls: list[ToolCall] = [
        ("prometheus.query_range", {"promql": f'{{job_id="{deps.incident.external_ref}"}}'}),
        ("nvml.xid_events", {}),
        ("nvml.throttle_reasons", {}),
    ]
    config_calls: list[ToolCall] = [
        ("k8s.get_pod" if k8s else "slurm.job_script", {}),
        ("env.versions", {}),
    ]
    if k8s:
        config_calls.append(("k8s.events", {}))
    else:
        log_calls.append(("slurm.sacct", {}))
    if agent is AgentName.KNOWLEDGE:
        query = " ".join([deps.incident.title, *hypotheses])
        return [("kb.search", {"query": query, "k": 4})]
    return {
        AgentName.LOG: log_calls,
        AgentName.METRICS: metric_calls,
        AgentName.CONFIG: config_calls,
        AgentName.SINGLE: log_calls,
    }[agent]


@dataclass
class SpecialistRun:
    """Holds partial results, so a timeout or an exhausted budget still yields what was found."""

    deps: Deps
    agent: AgentName
    question: str
    hypotheses: list[RootCause]
    round: int = 0
    prior_findings: list[Finding] = field(default_factory=list)
    prior_evidence: dict[str, Evidence] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)
    usage: StepUsage = field(default_factory=StepUsage)

    def __post_init__(self) -> None:
        allowed = TOOLS[self.agent]
        if not self.deps.config.pipeline.knowledge:
            allowed -= {"kb.search"}
        self.allowance = AgentAllowance(self.deps.budget)
        self.toolbox = Toolbox(
            self.deps.transport, self.deps.scope, self.allowance, allowed, self.deps.config.tool_timeout_s
        )
        self.book = EvidenceBook(self.deps.incident_id, self.agent, self.round)

    async def run(self) -> None:
        messages: list[Message] = [{"role": "user", "content": await self._opening()}]
        turns = self.deps.config.budgets.agent_turns
        reminded = False
        for turn in range(turns):
            last = reminded or turn == turns - 1 or self.allowance.remaining <= 0
            if last:
                messages[-1]["content"] += NO_MORE_TOOLS
            draft = await ask(self.deps, self.agent, self.agent, messages, AgentTurnDraft, self.usage)
            self.findings.extend(self.book.resolve(draft.findings))
            if last or (self.findings and (draft.done or not draft.tool_calls)):
                return
            if draft.tool_calls:
                output = await self._call_tools([(c.tool, c.args) for c in draft.tool_calls])
            else:
                output, reminded = NOTHING_REPORTED, True
            messages += [
                {"role": "assistant", "content": draft.model_dump_json()},
                {"role": "user", "content": output},
            ]

    async def _opening(self) -> str:
        specs = await self.toolbox.specs()
        catalogue = "\n".join(f"- {s.signature()}" for s in sorted(specs, key=lambda s: s.qualified))
        parts = [
            f"Tools available:\n{catalogue}",
            render_incident(self.deps.incident),
            f"Hypotheses to test: {', '.join(self.hypotheses) or 'none yet'}",
            f"Your question: {self.question}",
        ]
        if self.prior_findings:
            earlier = render_findings(self.prior_findings, self.prior_evidence)
            parts.append("Findings from earlier rounds:\n" + earlier)
        calls = opening_calls(self.agent, self.deps, self.hypotheses)
        parts.append(await self._call_tools([c for c in calls if c[0] in self.toolbox.allowed]))
        return "\n\n".join(parts)

    async def _call_tools(self, calls: list[ToolCall]) -> str:
        blocks = []
        for name, args in calls:
            try:
                record = await self.toolbox.call(name, args)
            except BudgetExceeded as exc:
                if exc.resource != "agent_tool_calls":
                    raise
                limit = self.deps.budget.limits.agent_tool_calls
                blocks.append(f"(your limit of {limit} tool calls is reached)")
                break
            blocks.append(render_tool_output(record, self.book.add(record)))
        return "\n\n".join(blocks)

    @property
    def records(self) -> list[CallRecord]:
        return self.toolbox.records

    def cited(self) -> list[Evidence]:
        labels = dict.fromkeys(label for f in self.findings for label in f.evidence)
        return [self.book.items[label] for label in labels]
