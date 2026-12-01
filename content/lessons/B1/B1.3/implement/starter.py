import numpy as np


def det3(A):
    """The determinant of a 3 by 3 matrix, by cofactor expansion along the first row."""
    ...


def solve_by_elimination(A, b):
    """Solve A w = b by Gaussian elimination with partial pivoting; ValueError if singular."""
    ...


def inverse2(A):
    """The inverse of a 2 by 2 matrix from the formula; ValueError if singular."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
A = np.array([[0.25, 0.55, 0.97], [0.55, 0.40, 0.00], [0.20, 0.05, 0.03]])   # Kingsmere, Otterburn, Fallowfield
target = np.array([0.60, 0.30, 0.10])
print(det3(A), np.linalg.det(A))
print(solve_by_elimination(A, target), np.linalg.solve(A, target))
