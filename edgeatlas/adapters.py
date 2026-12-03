import json

from .model import canonical, load_cases


def select_cases(cases=None, *, category=None, operation=None, version=None, scope=None, profile=None, reference=None, tag=None):
    if cases is None:
        cases=load_cases()
    return sorted((c for c in cases if
        (category is None or c["category"]==category) and
        (operation is None or c["operation"]==operation) and
        (version is None or c["introduced_in"]==version) and
        (scope is None or c["expectations"][0]["scope"]==scope) and
        (profile is None or c["expectations"][0]["profile"]==profile) and
        (reference is None or c["expectations"][0]["reference"]==reference) and
        (tag is None or tag in c["tags"])), key=lambda c:c["id"])


def read_jsonl(path):
    with open(path,encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def check_case(case, evaluator):
    expected=case["expectations"][0]["value"]
    actual=evaluator(case)
    if canonical(actual)!=canonical(expected):
        raise AssertionError(f"{case['id']}: expected {canonical(expected)}, got {canonical(actual)}")
    return actual


def pytest_params(cases):
    import pytest
    return [pytest.param(case,id=case["id"]) for case in cases]
