"""Build refund-agent.yaml and run three refund requests through it.

    pip install "super-semantics-vsl[spec]"
    python examples/governance-spec/run_refund_spec.py

The spec says what is gated and why; refund_rules.py implements each rule;
this file is the agent's code at the decision point: check the gates, act,
record the action.
"""

import asyncio
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # so the spec's "refund_rules:..." names import

from vsl_core import AutomationDeniedException, InMemoryLedgerStore, VerbaLedger  # noqa: E402
from vsl_core.spec import build_spec, check_spec  # noqa: E402

SPEC = HERE / "refund-agent.yaml"


def issue_refund(order_id: str, amount: float) -> str:  # the existing tool, unchanged
    return f"refunded ${amount} on {order_id}"


async def refund(spec, ledger, request: dict) -> str:
    decision_id = str(uuid.uuid4())
    try:
        await spec.check_decision("issue_refund", request, ledger=ledger, decision_id=decision_id)
    except AutomationDeniedException as denied:  # InvariantViolation is a subclass
        return f"blocked: {denied.reason}"
    result = issue_refund(request["order_id"], request["amount"])
    spec.record_action("issue_refund", ledger=ledger, decision_id=decision_id)
    return f"{result} ({ledger.enforcement(decision_id).value})"


async def main() -> None:
    for finding in check_spec(SPEC):
        print(finding)
    spec = build_spec(SPEC)
    print(f"built {spec.specification.name} v{spec.specification.version}: "
          f"{len(spec.invariants)} invariants, {len(spec.pre_nodes)} pre-nodes, "
          f"gates for issue_refund: {[g.name for g in spec.gates_for('issue_refund')]}")

    ledger = VerbaLedger(InMemoryLedgerStore())  # the spec says jsonl; in memory for the demo
    history = [40, 80]
    print(await refund(spec, ledger, {"order_id": "A100", "amount": 60, "customer_history": history}))
    print(await refund(spec, ledger, {"order_id": "A200", "amount": 900, "customer_history": history}))
    print(await refund(spec, ledger, {"order_id": "A300", "amount": 400, "customer_history": history}))
    report = ledger.audit()
    print(f"ledger: {len(list(ledger.store.all_entries()))} entries; audit open items: "
          f"{', '.join(report.checks_failed) or 'none'}")


if __name__ == "__main__":
    asyncio.run(main())
