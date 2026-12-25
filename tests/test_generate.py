import json

import pandas as pd

from ab_audit.config import DEFECT_RATES, N_CUSTOMERS, SEED
from ab_audit.generate import generate, write

TABLE_NAMES = [
    "customers",
    "campaigns",
    "assignments",
    "events",
    "products",
    "transactions",
]
DEFECT_NAMES = [
    "srm",
    "customer_in_both_groups",
    "missing_device_type",
    "traffic_source_casing",
    "event_before_campaign_start",
    "campaign_id_zero",
    "duplicate_event",
]


def test_generate_returns_all_tables():
    tables, _ = generate(seed=SEED)
    assert list(tables) == TABLE_NAMES
    assert all(isinstance(t, pd.DataFrame) for t in tables.values())


def test_ground_truth_lists_every_defect():
    _, truth = generate(seed=SEED)
    assert truth["seed"] == SEED
    assert list(truth["defects"]) == DEFECT_NAMES


def test_ground_truth_counts_match_planted_rates():
    _, truth = generate(seed=SEED)
    defects = truth["defects"]
    expected_device = round(DEFECT_RATES["missing_device_type"] * N_CUSTOMERS)
    expected_casing = round(DEFECT_RATES["traffic_source_casing"] * N_CUSTOMERS)
    assert len(defects["missing_device_type"]["customer_ids"]) == expected_device
    assert len(defects["traffic_source_casing"]["customer_ids"]) == expected_casing


def test_both_groups_truth_matches_assignments_table():
    tables, truth = generate(seed=SEED)
    duplicated = tables["assignments"]["customer_id"].duplicated().sum()
    assert duplicated == len(
        truth["defects"]["customer_in_both_groups"]["customer_ids"]
    )


def test_duplicate_event_truth_matches_events_table():
    tables, truth = generate(seed=SEED)
    duplicated = tables["events"]["event_id"].duplicated().sum()
    assert duplicated == len(truth["defects"]["duplicate_event"]["event_ids"])


def test_campaign_zero_truth_matches_events_table():
    tables, truth = generate(seed=SEED)
    events = tables["events"]
    zero_events = events.loc[events["campaign_id"] == 0, "event_id"].nunique()
    assert zero_events == len(truth["defects"]["campaign_id_zero"]["event_ids"])


def test_write_creates_csv_files_and_ground_truth(tmp_path):
    tables, truth = generate(seed=SEED)
    write(tables, truth, tmp_path)
    for name in TABLE_NAMES:
        assert (tmp_path / f"{name}.csv").exists()
    written = json.loads((tmp_path / "ground_truth.json").read_text())
    assert written == truth


def test_csv_row_counts_match_tables(tmp_path):
    tables, truth = generate(seed=SEED)
    write(tables, truth, tmp_path)
    for name, table in tables.items():
        assert len(pd.read_csv(tmp_path / f"{name}.csv")) == len(table)


def test_generate_reproducible_under_seed():
    first_tables, first_truth = generate(seed=SEED)
    second_tables, second_truth = generate(seed=SEED)
    for name in TABLE_NAMES:
        pd.testing.assert_frame_equal(first_tables[name], second_tables[name])
    assert first_truth == second_truth
