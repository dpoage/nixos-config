# Close the class, not the instance

A finding names one input. The re-review probes the neighbours of every finding, and each
sibling defect it finds costs another round. So before you fix a finding, name the class of
inputs it belongs to (the same parse, bound, arithmetic or state rule), fix the class, and
add a test for at least one other member of it.

