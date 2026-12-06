import math
from qcheck import check, expect

def nested_close(actual, expected, path="result"):
    if isinstance(expected, dict):
        expect.is_type(actual, dict, what=path)
        expect.equal(set(actual), set(expected), what=f"{path} keys")
        for key in expected:
            nested_close(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, (list, tuple)):
        expect.true(isinstance(actual, (list, tuple)) and len(actual) == len(expected), f"{path} length does not match")
        for index, (got, wanted) in enumerate(zip(actual, expected)):
            nested_close(got, wanted, f"{path}[{index}]")
    elif isinstance(expected, float):
        expect.true(isinstance(actual, (int, float)) and math.isclose(actual, expected, rel_tol=1e-8, abs_tol=1e-8), f"{path}: {actual!r} != {expected!r}")
    else:
        expect.equal(actual, expected, what=path)

@check("Visible apply case 1", category="correctness", concept='ml.kfold')
def visible_1(s):
    nested_close(s.call('group_company_quarters', *([{'date': '2024-Q1', 'company': 'Alden'}, {'date': '2024-Q2', 'company': 'Alden'}, {'date': '2024-Q3', 'company': 'Birch'}], 2, 1)), {'train_dates': ['2024-Q1', '2024-Q2'], 'validation_dates': ['2024-Q3'], 'train_companies': ['Alden'], 'validation_companies': ['Birch'], 'group_overlap': []})

@check("Invalid domain input is rejected", category="edge", concept='ml.kfold')
def invalid_input(s):
    expect.raises(ValueError, s.fn('group_company_quarters'), *([], 1, 1))

@check("The calculation is repeatable", category="quality", concept='ml.kfold')
def repeatable(s):
    first = s.call('group_company_quarters', *([{'date': '2024-Q1', 'company': 'Alden'}, {'date': '2024-Q2', 'company': 'Alden'}, {'date': '2024-Q3', 'company': 'Birch'}], 2, 1))
    expect.equal(first, s.call('group_company_quarters', *([{'date': '2024-Q1', 'company': 'Alden'}, {'date': '2024-Q2', 'company': 'Alden'}, {'date': '2024-Q3', 'company': 'Birch'}], 2, 1)), what="repeat result")

@check("The public function is documented", category="quality", concept='ml.kfold')
def documented(s):
    expect.true(s.has_docstring('group_company_quarters'), "Document the public task contract.")

@check("Caller-owned records are not mutated", category="quality", concept='ml.kfold')
def unchanged(s):
    s.expect_no_mutation('group_company_quarters', *([{'date': '2024-Q1', 'company': 'Alden'}, {'date': '2024-Q2', 'company': 'Alden'}, {'date': '2024-Q3', 'company': 'Birch'}], 2, 1))

@check("Hidden check", hidden=True, category='edge', concept='ml.grouped_time_cv', feedback="A hidden case changes the domain inputs while preserving the named concept and information boundary. Apply the general calculation or decision rule rather than memorising a visible row.")
def hidden_1(s):
    nested_close(s.call('group_company_quarters', *([{'date': '2024-Q1', 'company': 'Alden'}, {'date': '2024-Q2', 'company': 'Alden'}], 1, 1)), {'train_dates': ['2024-Q1'], 'validation_dates': ['2024-Q2'], 'train_companies': ['Alden'], 'validation_companies': ['Alden'], 'group_overlap': ['Alden']})
