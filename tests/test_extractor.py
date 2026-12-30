"""Tests for structured resume extraction: dates, experience relevance, and degrees."""

from __future__ import annotations

import pytest

from sharingan.extractor import extract_education, extract_experience_years, segment_sections

SKILLS_UNDER_TEST = {"Python", "SQL", "Machine Learning"}


def test_experience_dates_and_missing_dates() -> None:
    sec_with_dates = segment_sections("EXPERIENCE\nIntern, Lab (Jan 2024 - Dec 2024)\nBuilt models.")
    years, warnings = extract_experience_years(sec_with_dates)
    assert years is not None and years >= 0.9
    assert not warnings

    sec_no_dates = segment_sections("EXPERIENCE\nData Analyst, RetailMetrics\nBuilt models.")
    years_missing, warnings_missing = extract_experience_years(sec_no_dates)
    assert years_missing is None
    assert len(warnings_missing) == 1


def test_overlapping_experience_and_unrelated_employment() -> None:
    # Overlapping internships: Jan-Jun 2024 (6m) + Mar-Aug 2024 (6m) -> merged 8 months (~0.67 yrs)
    sec_overlap = segment_sections(
        "EXPERIENCE\n"
        "ML Intern, Lab A (Jan 2024 - Jun 2024)\n"
        "- Built Python models.\n"
        "Data Intern, Lab B (Mar 2024 - Aug 2024)\n"
        "- Built SQL pipelines.\n"
    )
    years, _ = extract_experience_years(sec_overlap, jd_skills={"Python", "SQL"})
    assert years is not None and 0.6 <= years <= 0.75

    # Unrelated non-technical employment must receive 0.0 relevant experience
    sec_unrelated = segment_sections(
        "EXPERIENCE\n"
        "Digital Marketing Executive, BrandSpark (Jan 2023 - Dec 2024)\n"
        "- Managed social media campaigns and SEO content.\n"
    )
    rel_years, warnings = extract_experience_years(sec_unrelated, jd_skills={"Python", "PyTorch"})
    assert rel_years == 0.0
    assert any("unrelated" in w.lower() for w in warnings)


def test_education_no_false_positives_on_be_or_ms() -> None:
    text = "SUMMARY\nThe pipeline should be fast and respond in 5 ms.\nSKILLS\nPython, SQL\n"
    sec = segment_sections(text)
    edu, _ = extract_education(sec, text)
    assert edu == []


@pytest.mark.parametrize(
    "dates",
    ["01/2024 - 12/2024", "Jan '24 - Dec '24", "Jan. 2024 - Dec. 2024", "Jan - Dec 2024", "January 2024 to December 2024"],
)
def test_common_date_formats(dates: str) -> None:
    sections = segment_sections(f"EXPERIENCE\nML Intern, Lab ({dates})\n- Built Python models.")
    years, _ = extract_experience_years(sections, SKILLS_UNDER_TEST)
    assert years == 1.0


@pytest.mark.parametrize("title", ["Digital Marketing Intern", "Sales Associate, AI Model Store"])
def test_unrelated_roles_earn_no_experience(title: str) -> None:
    sections = segment_sections(f"EXPERIENCE\n{title} (Jan 2020 - Dec 2024)\n- Ran campaigns.")
    years, _ = extract_experience_years(sections, SKILLS_UNDER_TEST)
    assert years == 0.0


def test_title_above_date_line_stays_with_its_role() -> None:
    sections = segment_sections(
        "EXPERIENCE\nSales Associate, Shop\nJan 2020 - Dec 2022\n- Sold phones.\n"
        "ML Intern, Lab\nJan 2024 - Mar 2024\n- Built Python models."
    )
    years, _ = extract_experience_years(sections, SKILLS_UNDER_TEST)
    assert years == 0.25


@pytest.mark.parametrize("line", ["BE in Computer Science", "MS in Data Science", "BS in Mathematics", "b.e. computer science", "M.E. (CSE)"])
def test_degree_forms(line: str) -> None:
    found, _ = extract_education({"education": [line]}, line)
    assert found


@pytest.mark.parametrize("line", ["I want to be a developer", "Cut latency to 20 ms", "Used MS Excel daily"])
def test_ordinary_words_are_not_degrees(line: str) -> None:
    found, _ = extract_education({}, line)
    assert not found


def test_project_dates_not_counted_as_employment_and_present_date() -> None:
    # Dates inside PROJECTS must not count as formal employment duration
    sec_proj_only = segment_sections(
        "PROJECTS\n"
        "Churn Predictor (Jan 2023 - Dec 2024)\n"
        "- Built Python and Scikit-learn models.\n"
    )
    proj_years, _ = extract_experience_years(sec_proj_only, SKILLS_UNDER_TEST)
    assert proj_years is None

    # "Jan 2024 - Present" (hyphen and Unicode en-dash) must resolve to >= 1.0 years
    for dash in ("-", "\u2013"):
        sec_present = segment_sections(
            f"EXPERIENCE\n"
            f"ML Engineer, Acme (Jan 2024 {dash} Present)\n"
            f"- Built Python and PyTorch pipelines.\n"
        )
        present_years, _ = extract_experience_years(sec_present, SKILLS_UNDER_TEST)
        assert present_years is not None and present_years >= 1.0
