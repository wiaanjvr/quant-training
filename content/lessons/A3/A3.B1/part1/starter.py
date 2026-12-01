# The data desk audit, part 1: find every discrepancy.
# Write reconcile_positions, reconcile_prices and reconcile_transactions to Dev's specification.
#
# In your workspace, as they arrived: custodian_positions_2026-10-31.csv, prices_feed_with_gaps.csv and
# transactions_export.csv. From our books: holdings.csv, prices.csv and transactions.csv. From
# operations: corporate_actions.csv.

import numpy as np
import pandas as pd
