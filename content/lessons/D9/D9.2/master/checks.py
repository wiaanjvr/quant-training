from qcheck import check, expect

@check("The interface returns the required train dates evidence", concept='ml.cross_sectional_ml')
def result_shape(s):
    got=s.call('panel_rank_split', ['2025-01', '2025-01', '2025-02', '2025-03'], [0.1, 0.2, 0.3, 0.4], 2)
    for key in ('train_dates', 'test_dates', 'train_rows', 'test_rows', 'train_mean', 'leakage'): expect.true(key in got, f"Missing required result {key}")

@check("The central test_dates calculation is correct for case 1", category="numerical", concept='ml.cross_sectional_ml')
def numerical_case_1(s):
    got=s.call('panel_rank_split', ['2025-01', '2025-01', '2025-02', '2025-03'], [0.1, 0.2, 0.3, 0.4], 2)
    expect.equal(got['test_dates'], ['2025-03'], what='test_dates')

@check("The central train_rows calculation is correct for case 2", category="numerical", concept='ml.cross_sectional_ml')
def numerical_case_2(s):
    got=s.call('panel_rank_split', [1, 2, 3], [1, 2, 3])
    expect.close(got['train_rows'], 2, tol=1e-8, what='train_rows')

@check("The diagnostic reports leakage consistently", category="quality", concept='ml.cross_sectional_ml')
def diagnostic_consistency(s):
    got=s.call('panel_rank_split', ['2025-01', '2025-01', '2025-02', '2025-03'], [0.1, 0.2, 0.3, 0.4], 2)
    expect.equal(got['leakage'], False, what='leakage')

@check("The implementation is documented at the firm interface", category="quality", concept='ml.cross_sectional_ml')
def documented(s):
    expect.true(s.has_docstring('panel_rank_split'), "The public calculation needs a concise docstring.")

@check("Invalid boundary inputs fail loudly", category="edge", concept='ml.cross_sectional_ml')
def invalid_boundary(s):
    expect.raises(ValueError, s.fn('panel_rank_split'), *([], []))

@check("Hidden check", hidden=True, category="numerical", concept='ml.cross_sectional_ml', feedback="Re-evaluate the central mechanism on an independent boundary-scale case; validate units and dimensions before returning it.")
def hidden_alternate(s):
    got=s.call('panel_rank_split', ['2024', '2024', '2025', '2026'], [1, 2, 4, 8], 2)
    expect.equal(got['train_dates'], ['2024', '2025'], what='train_dates')

@check("Hidden check", hidden=True, category="edge", concept='ml.cross_sectional_ml', feedback="Reject incompatible dimensions, impossible parameters or unusable observations rather than allowing a downstream calculation to hide the fault.")
def hidden_invalid(s):
    expect.raises(ValueError, s.fn('panel_rank_split'), *(['a'], [1], 1))
