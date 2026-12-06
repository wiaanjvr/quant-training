def group_company_quarters(rows, initial_dates, dates_per_fold):
    """Keep company groups on one side of each fold."""
    if not isinstance(rows, list) or not rows or initial_dates < 1 or dates_per_fold < 1:
        raise ValueError("rows and fold sizes are invalid")
    if any(not isinstance(row, dict) or set(row) != {"date", "company"} for row in rows):
        raise ValueError("rows need date and company")
    dates = sorted(set(row["date"] for row in rows))
    if initial_dates + dates_per_fold > len(dates):
        raise ValueError("not enough distinct dates")
    train_dates = dates[:initial_dates]
    validation_dates = dates[initial_dates:initial_dates + dates_per_fold]
    train_companies = {row["company"] for row in rows if row["date"] in train_dates}
    validation_companies = {row["company"] for row in rows if row["date"] in validation_dates}
    return {"train_dates": train_dates, "validation_dates": validation_dates, "train_companies": sorted(train_companies), "validation_companies": sorted(validation_companies), "group_overlap": sorted(train_companies & validation_companies)}
