from src.risk.ifrs9 import determine_stage, lgd_for_product


def test_stage_3_for_90_plus_dpd():
    assert determine_stage(90, 0.02) == 3


def test_stage_2_for_high_pd():
    assert determine_stage(0, 0.15) == 2


def test_stage_1_for_performing_low_risk():
    assert determine_stage(0, 0.02) == 1


def test_mortgage_lgd_lower_than_personal():
    assert lgd_for_product("mortgage") < lgd_for_product("personal")
