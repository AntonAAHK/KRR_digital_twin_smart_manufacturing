"""Implement your RDF digital twin here."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from rdflib import Graph, Literal, Namespace, RDF

from student_code.provided.kg_to_asp import asp_name, graph_to_asp
from student_code.provided.owl_reasoner import run_owl_reasoner

EX = Namespace("https://example.org/krr-manufacturing#")


class DigitalTwin:
    def __init__(self, ontology_path: Path) -> None:
        self.ontology_path = ontology_path
        # This graph is the semantic view used by queries and ASP export.
        self.graph = Graph()
        # Added for step 2.
        self.history = Graph()

        # Added for step 6
        self.last_state: dict[str, str] = {}
        self.state_changes: list[dict] = []


        self.observation_counter = 0
        # Map normalized ASP names back to exact simulator IDs (e.g. joba1 -> JobA1).
        self.entity_names: dict[str, str] = {}

    def update(self, snapshot: dict[str, Any], observations: Iterable[dict[str, Any]]) -> None:
        """Update the RDF graph from the latest simulator state.

        TODO Task 3:
        - 1. rebuild the graph from the ontology and current asserted facts;
        - 2. preserve observation history if desired;
        - 3. represent current machine states without retaining stale states;
        - 4. represent products and production jobs;
        - 5. represent next and completed operations and current assignments;
        - 6. translate sensor observations into RDF individuals;
        - 7. invoke self.reason() after the explicit graph is complete.
        """

        # 1. reload graph
        self.graph = Graph()
        self.graph.parse(self.ontology_path)

        # 2. 
        self.graph += self.history


        # 3. Current machine states
        for machine_id, machine in snapshot["machines"].items():
            self.graph.add((EX[machine_id], EX.hasState, Literal(machine["state"])))
            self.remember(machine_id)

        # 4. Products

        for product_id, product in snapshot["products"].items():
            self.graph.add((EX[product_id], RDF.type, EX[product["product_type"]]))
            self.remember(product_id)

        # 4. Production jobs

        for job_id, job in snapshot["jobs"].items():
            self.graph.add((EX[job_id], RDF.type, EX.ProductionJob))
            self.graph.add((EX[job_id], EX.producesProduct, EX[job["product"]]))
            self.graph.add((EX[job_id], EX.hasState, Literal(job["state"])))
            for operation in job["route"]:
                self.graph.add((EX[job_id], EX.requiresOperation, EX[operation]))
            self.remember(job_id)

            # 5. Next operation
            if job["next_operation"]:
                self.graph.add((EX[job_id], EX.hasNextOperation, EX[job["next_operation"]]))

            # 5. Completed operations
            for operation in job["completed_operations"]:
                self.graph.add((EX[job_id], EX.hasCompletedOperation, EX[operation]))

            # 5. Current assignment
            if job["assigned_machine"]:
                self.graph.add((EX[job_id], EX.assignedTo, EX[job["assigned_machine"]]))

        # 6. Log sensor observations become RDF individuals
        for obs in observations:
            if obs["type"] != "SensorObservation":
                continue
            self.observation_counter += 1
            machine, state = obs["observes"], obs["value"]
            previous = self.last_state.get(machine)
            if previous != state:
                self.state_changes.append({
                    "tick": obs["tick"], "sensor": obs["sensor"],
                    "machine": machine, "from": previous, "to": state,
                })
                print(f"tick {obs['tick']}: {machine} {previous} -> {state} (via {obs['sensor']})")
                node = EX[f"StateChange{len(self.state_changes)}"]
                for triple in [
                    (node, RDF.type, EX.Observation),
                    (node, EX.observedBy, EX[obs["sensor"]]),
                    (node, EX.observedMachine, EX[machine]),
                    (node, EX.observedState, Literal(state)),
                    (node, EX.atTick, Literal(obs["tick"])),
                ]:
                    self.graph.add(triple)
                    self.history.add(triple)
                self.last_state[machine] = state

        print(f"History length: {len(self.history)}")
        # 7. invoke reasoner
        self.reason()

    def reason(self) -> None:
        """Materialize OWL 2 RL over the current asserted graph."""
        self.graph = run_owl_reasoner(self.graph)

    def query_file(self, path: Path) -> list[dict[str, str]]:
        """Provided SPARQL execution helper."""
        # SELECT bindings become dictionaries keyed by SPARQL variable name.
        # Values are strings for display; datatype information is not retained here.
        rows = self.graph.query(path.read_text(encoding="utf-8"))
        return [{str(key): str(value) for key, value in row.asdict().items()} for row in rows]

    def to_asp(self) -> str:
        """Use the KG-to-ASP adapter you complete."""
        return graph_to_asp(self.graph)

    def remember(self, identifier: str) -> None:
        """Register simulator IDs while you represent their entities in RDF."""
        self.entity_names[asp_name(identifier)] = identifier

    def simulator_name(self, identifier: str) -> str:
        """Resolve an ASP name for an action; register job IDs with remember()."""
        return self.entity_names.get(identifier, identifier.upper() if identifier.startswith("m") else identifier)


# FOR TESTING THE FILE WORKS
if __name__ == "__main__":
    from simulator.simulator import ManufacturingSimulator

    ontology = Path(__file__).resolve().parents[1] / "ontology" / "manufacturing.ttl"
    queries = Path(__file__).resolve().parents[1] / "queries"
    sim = ManufacturingSimulator()
    twin = DigitalTwin(ontology)

    def run_queries(title: str) -> None:
        print(f"\n===== {title} =====")
        for query in sorted(queries.glob("q*.rq")):
            print(query.name)
            rows = twin.query_file(query)
            if not rows:
                print("  (no rows)")
            for row in rows:
                print(" ", {k: v.split("#")[-1] for k, v in row.items()})

    # Stage 1: initial state
    twin.update(sim.snapshot(), sim.observations())
    run_queries("Stage 1: start")

    # Stage 2: JobA1 assigned to M1
    events = sim.step({"type": "assign_job", "job": "JobA1", "machine": "M1"})
    twin.update(sim.snapshot(), events)
    run_queries("Stage 2: M1 is processing JobA1")

    # Stage 3: Drilling finished
    events = sim.step() + sim.step()
    twin.update(sim.snapshot(), events)
    run_queries("Stage 3: Drilling completed")


        # Reasoning checks (final graph)
    caps = {(r["machine"].split("#")[-1], r["operation"].split("#")[-1])
            for r in twin.query_file(queries / "q4_machine_capabilities.rq")}
    assert ("M1", "Drilling") in caps and ("M2", "Milling") in caps, "capabilities not inferred"

    sensors = {r["machine"].split("#")[-1]: r["sensor"].split("#")[-1]
               for r in twin.query_file(queries / "q7_sensor_state.rq")}
    assert sensors["M1"] == "Sensor1", "monitoredBy not inferred from monitors"

    ops = {r["operation"].split("#")[-1]
           for r in twin.query_file(queries / "q8_required_operations.rq")}
    assert ops == {"Drilling", "Assembly", "Inspection"}, "product operations not inferred"

    print("\nAll reasoning checks passed.")

    """
    def show_states(title: str) -> None:
        print(title)
        for node, state in sorted(twin.graph.subject_objects(EX.hasState)):
            print(" ", node.split("#")[1], state)

    def show_progress(title: str) -> None:
        print(title)
        for prop in (EX.hasNextOperation, EX.hasCompletedOperation, EX.assignedTo):
            for job, value in sorted(twin.graph.subject_objects(prop)):
                print(" ", job.split("#")[1], prop.split("#")[1], value.split("#")[1])

    # The initial readings are still waiting in the queue
    twin.update(sim.snapshot(), sim.observations())
    show_states("First update:")

    # Assign JobA1 to M1 (assignment and one tick)
    events = sim.step({"type": "assign_job", "job": "JobA1", "machine": "M1"})
    twin.update(sim.snapshot(), events)
    show_states("After assigning JobA1 to M1:")
    show_progress("Job progress:")

    # Two more ticks, so Drilling finishes
    events = sim.step() + sim.step()
    twin.update(sim.snapshot(), events)
    show_progress("After Drilling completes:")

    print("Products' required operations (inferred):")
    for p, op in sorted(twin.graph.subject_objects(EX.productRequiresOperation)):
        print(" ", p.split("#")[1], op.split("#")[1])

    print("Observation counter:", twin.observation_counter)
    print("State changes logged:", len(twin.state_changes))

    print("Observations in the graph:")
    for node in sorted(twin.graph.subjects(RDF.type, EX.Observation)):
        machine = twin.graph.value(node, EX.observedMachine)
        state = twin.graph.value(node, EX.observedState)
        tick = twin.graph.value(node, EX.atTick)
        print(" ", node.split("#")[1], machine.split("#")[1], state, "tick", tick)
        """