import pytest

from ab_audit.audit import load_database
from ab_audit.config import SEED
from ab_audit.generate import generate, write
from ab_audit.recover import recover_ids, recover_srm


@pytest.fixture(scope="session")
def recovery(tmp_path_factory):
    out = tmp_path_factory.mktemp("data")
    tables, truth = generate(SEED)
    write(tables, truth, out)
    conn = load_database(out)
    return recover_ids(conn, truth).set_index("check"), recover_srm(conn, truth)


def test_early_events_campaign_join(recovery):
    ids, _ = recovery
    row = ids.loc["early events, campaign join"]
    assert row["caught"] == 489
    assert row["missed"] == 18
    assert row["false_positives"] == 0


def test_early_events_assignment_join(recovery):
    ids, _ = recovery
    row = ids.loc["early events, assignment join"]
    assert row["caught"] == 507
    assert row["false_positives"] == 0


def test_other_defects_fully_caught(recovery):
    ids, _ = recovery
    others = ids.drop(["early events, campaign join", "early events, assignment join"])
    assert (others["missed"] == 0).all()
    assert (others["false_positives"] == 0).all()


def test_srm_detected(recovery):
    _, srm = recovery
    assert srm["detected"]
