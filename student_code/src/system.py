"""Implement your observe-represent-reason-decide-act loop."""

from __future__ import annotations

import argparse
from pathlib import Path

from simulator.simulator import ManufacturingSimulator
from student_code.src.asp_reasoner import AspReasoner
from student_code.src.digital_twin import DigitalTwin

ROOT = Path(__file__).resolve().parents[2]
STUDENT_CODE = ROOT / "student_code"


def run(scenario: Path, max_ticks: int = 60) -> dict:
    simulator = ManufacturingSimulator.from_file(scenario)
    twin = DigitalTwin(STUDENT_CODE / "ontology" / "manufacturing.ttl")
    reasoner = AspReasoner(STUDENT_CODE / "asp" / "decision.lp")
    queries = STUDENT_CODE / "queries"
    # Initial events include job creation and machine-state sensor readings.
    # observations() consumes events; step() returns the next batch.
    observations = simulator.observations()

    assignments_made = []
    rejected = []

    # 7. Repeat until max_ticks
    for i in range(max_ticks):

        # 1. Read simulator.snapshot() and observations.
        snapshot = simulator.snapshot()

        # 2. Update and reason over the graph
        twin.update(snapshot, observations)

        # 7. Repeat until graph is complete
        if simulator.is_complete():
            break

        print(f"\n####### tick {simulator.tick} ######")

        # 3. Run SPARQL competency queries
        print(f"\n--- tick {simulator.tick} ---")
        for query in sorted(queries.glob("q*.rq")):
            rows = twin.query_file(query)
            print(f"  {query.stem}: {len(rows)} row(s)")
            for row in rows:
                print("    ", {k: v.split("#")[-1] for k, v in row.items()})

        # 4. Translate the graph into ASP
        asp_facts = twin.to_asp()

        # 5. Reason with ASP
        result = reasoner.decide(asp_facts, twin)

        # 6. Send result.actions to simulator.step
        observations = simulator.step(result.actions)

        # Only for validation
        for action in result.actions:
            assignments_made.append((simulator.tick, action["job"], action["machine"]))
            print(f"  assign {action['job']} -> {action['machine']}")
        for event in observations:
            if event["type"] == "ActionResult" and not event["accepted"]:
                rejected.append(event)
                print("  REJECTED:", event["reason"])

    return {
        "complete": simulator.is_complete(),
        "ticks": i,
        "assignments": assignments_made,
        "rejected_actions": rejected,
    }

def main() -> None:
    """Read command-line options and invoke the control loop you implement."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scenario",
        type=Path,
        default=ROOT / "simulator" / "scenarios" / "normal_flow.json",
    )
    parser.add_argument("--max-ticks", type=int, default=60)
    args = parser.parse_args()
    print(run(args.scenario, args.max_ticks))


if __name__ == "__main__":
    main()
