C8.5 (Time-series analysis) and its drills. Run with the sandbox Python from this folder:

    mkdir -p out && python gen_c85.py out          # pairs.csv -> C8.5/apply/files, adviser_pair.csv -> C8.5/master/files
    python gen_drill_halsey.py out                  # halsey_monthly.csv -> reviews/c8_5_smoothed_valuations/files
    python figures_c85.py                           # every figure in the prose, briefs and debriefs
    python spurious_truth.py                        # the true |t| > 1.96 shares the Implement checks use
    python check_power.py                           # Dickey-Fuller power against phi = 0.99 (understand.md, Explore)

tsref.py holds the independent reference statistics (c8_definitions.md section 6).
