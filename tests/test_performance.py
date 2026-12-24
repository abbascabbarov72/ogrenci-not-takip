"""Performans duman testi (#17): orta büyüklükte veriyle süre sınırları.

Sınırlar bilerek geniş tutulmuştur (CI makineleri yavaş olabilir); ayrıntılı
ölçümler için: python tools/benchmark.py 1000
"""

import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "benchmark", Path(__file__).resolve().parent.parent / "tools" / "benchmark.py")
benchmark = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(benchmark)

LIMITS = {
    "Tek öğrenci karnesi (student_report)": 0.5,
    "Ders çizelgesi (course_sheet)": 2.0,
    "Sınıf özeti (class_summary)": 5.0,
    "Sınıf raporu PDF": 10.0,
    "Sınıf raporu Excel": 10.0,
}


@pytest.mark.slow
def test_reports_scale_to_300_students():
    sizes, results = benchmark.run(300)
    assert sizes["not"] == 300 * 5 * 4 and sizes["yoklama satırı"] == 300 * 5 * 14
    timings = dict(results)
    for label, limit in LIMITS.items():
        assert timings[label] < limit, f"{label}: {timings[label]:.2f} sn > {limit} sn"
