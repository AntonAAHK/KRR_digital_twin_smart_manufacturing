from rdflib import Graph, Namespace
from owlrl import DeductiveClosure, OWLRL_Semantics

EX = Namespace("https://example.org/krr-manufacturing#")

g = Graph().parse("student_code/ontology/manufacturing.ttl")

print("BEFORE reasoning:", len(g), "triples")
print("Capabilities:", list(g.subject_objects(EX.canPerformOperation)))

# Run the OWL 2 RL reasoner
DeductiveClosure(OWLRL_Semantics).expand(g)

print()
print("AFTER reasoning:", len(g), "triples")
for machine, op in sorted(g.subject_objects(EX.canPerformOperation)):
    print(machine.split("#")[-1], "can perform", op.split("#")[-1])
