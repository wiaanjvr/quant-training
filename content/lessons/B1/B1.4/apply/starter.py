# Ingrid's question: daily_returns, portfolio_volatility, naive_volatility and correlation_heatmap.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

fund_prices = pd.read_csv("fund_prices.csv")
funds = ["MWEI", "HAEF", "SGBE", "KGLD"]
weights = [0.40, 0.15, 0.35, 0.10]
