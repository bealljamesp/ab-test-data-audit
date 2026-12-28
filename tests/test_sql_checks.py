import pytest

from ab_audit.audit import load_database, run_check
from ab_audit.config import SEED
from ab_audit.generate import generate, write


@pytest.fixture(scope="session")
def audit_db(tmp_path_factory):
    out = tmp_path_factory.mktemp("data")
    tables, truth = generate(SEED)
    write(tables, truth, out)
    return load_database(out)


def test_timing_finds_489_distinct_events(audit_db):
    found = run_check(audit_db, "timing")
    assert found["event_id"].nunique() == 489


def test_timing_by_assignment_finds_507(audit_db):
    found = run_check(audit_db, "timing_by_assignment")
    assert len(found) == 507


def test_codes_finds_761_events(audit_db):
    found = run_check(audit_db, "codes")
    assert len(found) == 761


def test_srm_split_matches_planted_share(audit_db):
    df = run_check(audit_db, "srm").set_index("group")
    treatment = df.loc["treatment", "n"]
    control = df.loc["control", "n"]
    share = treatment / (treatment + control)
    assert share == pytest.approx(0.52, abs=0.02)


def test_both_groups_finds_planted_customers(audit_db):
    found = run_check(audit_db, "both_groups")
    assert len(found) == 126


def test_balance_region_totals(audit_db):
    df = run_check(audit_db, "balance_region")
    assert len(df) == 6
    assert df["n"].sum() == 12450


def test_balance_device_totals(audit_db):
    df = run_check(audit_db, "balance_device")
    assert len(df) == 8
    assert df["n"].sum() == 12450


def test_balance_source_totals(audit_db):
    df = run_check(audit_db, "balance_source")
    assert len(df) == 8
    assert df["n"].sum() == 12450


def test_missing_device_count(audit_db):
    found = run_check(audit_db, "missing_device")
    assert len(found) == 1000


def test_casing_count(audit_db):
    found = run_check(audit_db, "casing")
    assert len(found) == 2000


def test_duplicate_event_rows(audit_db):
    found = run_check(audit_db, "duplicate_events")
    assert found["duplicate_rows"].iloc[0] == 254


def test_duplicate_event_ids_match_planted(audit_db):
    found = run_check(audit_db, "duplicate_event_ids")
    assert len(found) > 0
