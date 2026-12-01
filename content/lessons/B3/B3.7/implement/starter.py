import numpy as np

EQUITY = [-0.20, 0.06, 0.18]   # rows
GOLD = [-0.18, 0.02, 0.26]     # columns
JOINT = [[0.02, 0.05, 0.08],
         [0.10, 0.30, 0.10],
         [0.13, 0.17, 0.05]]


def marginals(joint):
    """Row and column totals: the distributions of X and of Y on their own."""
    ...


def conditional_y(joint, i):
    """The distribution of Y given that X takes its i-th value."""
    ...


def conditional_means(joint, y_values):
    """E[Y | X = x] for each row."""
    ...


def covariance(joint, x_values, y_values):
    """Cov(X, Y) from the joint table."""
    ...


def correlation(joint, x_values, y_values):
    """The correlation of X and Y."""
    ...


def mix_sd(joint, x_values, y_values, w):
    """Standard deviation of wX + (1 - w)Y."""
    ...
