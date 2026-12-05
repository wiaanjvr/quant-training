"""Generate the pinned Milestone 5 synthetic ML panel exactly."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
TARGET = ROOT / "content" / "datasets" / "v1" / "ml"

PANEL = """date,ticker,sector,payout_cover,margin_change,volatility,market_return,next_cut
2024-01-31,ABE,Industrials,1.8,0.02,0.18,0.01,0
2024-01-31,BRS,Healthcare,1.1,-0.03,0.21,-0.01,1
2024-01-31,CED,Technology,2.4,0.01,0.16,0.02,0
2024-01-31,DUN,Financials,0.9,-0.04,0.25,-0.02,1
2024-01-31,ELM,Consumer,1.6,0.00,0.19,0.00,0
2024-02-29,ABE,Industrials,1.7,-0.01,0.19,0.00,0
2024-02-29,BRS,Healthcare,1.0,-0.05,0.23,-0.03,1
2024-02-29,CED,Technology,2.5,0.02,0.15,0.03,0
2024-02-29,DUN,Financials,0.8,-0.06,0.27,-0.04,1
2024-02-29,ELM,Consumer,1.5,-0.02,0.20,-0.01,0
2024-03-29,ABE,Industrials,1.9,0.03,0.17,0.02,0
2024-03-29,BRS,Healthcare,1.2,-0.02,0.20,0.01,0
2024-03-29,CED,Technology,2.3,0.01,0.17,0.01,0
2024-03-29,DUN,Financials,1.0,-0.03,0.24,-0.02,1
2024-03-29,ELM,Consumer,1.7,0.01,0.18,0.02,0
2024-04-30,ABE,Industrials,1.6,-0.02,0.21,-0.02,0
2024-04-30,BRS,Healthcare,0.9,-0.07,0.26,-0.04,1
2024-04-30,CED,Technology,2.6,0.04,0.14,0.04,0
2024-04-30,DUN,Financials,0.7,-0.08,0.29,-0.05,1
2024-04-30,ELM,Consumer,1.4,-0.03,0.22,-0.03,1
2024-05-31,ABE,Industrials,1.8,0.01,0.18,0.01,0
2024-05-31,BRS,Healthcare,1.1,-0.04,0.22,-0.01,1
2024-05-31,CED,Technology,2.4,0.02,0.16,0.02,0
2024-05-31,DUN,Financials,0.9,-0.05,0.25,-0.02,1
2024-05-31,ELM,Consumer,1.6,0.00,0.19,0.00,0
2024-06-28,ABE,Industrials,2.0,0.04,0.16,0.03,0
2024-06-28,BRS,Healthcare,1.3,-0.01,0.19,0.01,0
2024-06-28,CED,Technology,2.7,0.03,0.13,0.03,0
2024-06-28,DUN,Financials,1.1,-0.02,0.23,0.00,0
2024-06-28,ELM,Consumer,1.8,0.02,0.17,0.02,0
2024-07-31,ABE,Industrials,1.7,-0.01,0.20,-0.01,0
2024-07-31,BRS,Healthcare,1.0,-0.06,0.24,-0.03,1
2024-07-31,CED,Technology,2.5,0.01,0.15,0.02,0
2024-07-31,DUN,Financials,0.8,-0.07,0.28,-0.04,1
2024-07-31,ELM,Consumer,1.5,-0.02,0.21,-0.02,0
2024-08-30,ABE,Industrials,1.9,0.02,0.17,0.02,0
2024-08-30,BRS,Healthcare,1.2,-0.03,0.21,-0.01,0
2024-08-30,CED,Technology,2.6,0.04,0.14,0.04,0
2024-08-30,DUN,Financials,1.0,-0.04,0.24,-0.02,1
2024-08-30,ELM,Consumer,1.7,0.01,0.18,0.01,0
2024-09-30,ABE,Industrials,1.6,-0.02,0.22,-0.02,0
2024-09-30,BRS,Healthcare,0.8,-0.08,0.27,-0.05,1
2024-09-30,CED,Technology,2.8,0.05,0.12,0.05,0
2024-09-30,DUN,Financials,0.6,-0.09,0.31,-0.06,1
2024-09-30,ELM,Consumer,1.3,-0.04,0.23,-0.03,1
"""


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    path = TARGET / "panel.csv"
    path.write_text(PANEL, encoding="utf-8", newline="")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {
        "name": "machine-learning-panel",
        "description": "A deliberately small, monthly, company-panel dataset for D1-D9 ML laboratory lessons.",
        "files": {
            "panel.csv": {
                "sha256": digest,
                "rows": 45,
                "columns": ["date", "ticker", "sector", "payout_cover", "margin_change", "volatility", "market_return", "next_cut"],
            }
        },
        "target": "next_cut",
        "date_column": "date",
        "forbidden_features": ["next_cut"],
        "baseline": "Majority class",
        "limitations": "Synthetic panel; no historical predictive performance is proof of future profitability.",
    }
    (TARGET / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(digest)


if __name__ == "__main__":
    main()
