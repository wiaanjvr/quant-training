# Explore: the firm's package is in your workspace, as a folder called vh.
# Change things, run, and read the output. Nothing here is graded.

import sys

import vh.returns
from vh.formatting import as_percent

growth = vh.returns.simple_return(84.20, 91.75)
print("Return:", as_percent(growth))

# Every module knows its own name and the file it was loaded from.
print("This file runs as:   ", __name__)
print("The module is called:", vh.returns.__name__)
print("It was loaded from:  ", vh.returns.__file__)

# The folders Python searches when it meets an import, in order.
for folder in sys.path:
    print("searches:", folder)

# Which Python is running, and which Python it was created from.
print("Environment:", sys.prefix)
print("Base Python:", sys.base_prefix)
print("In a virtual environment:", sys.prefix != sys.base_prefix)
