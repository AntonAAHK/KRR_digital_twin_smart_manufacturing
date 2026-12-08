""""
Use thie file to check the .ttl file with 
python check_ttl.py 
""""

from rdflib import Graph

g = Graph().parse("student_code/ontology/manufacturing.ttl")
print("OK,", len(g), "triples")
