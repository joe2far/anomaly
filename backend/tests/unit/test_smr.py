"""SMR cross-check."""

import pytest

from anomaly.datasources.smr_nms import SMRMonuments


@pytest.mark.asyncio
async def test_find_nearest_returns_rathcroghan():
    smr = SMRMonuments()
    # Very close to the Rathcroghan fixture point (-8.292, 53.774)
    match = await smr.find_nearest(-8.292, 53.774, max_distance_m=200)
    assert match is not None
    assert match["classid"] == "RO022-053"
    assert match["county"] == "Roscommon"


@pytest.mark.asyncio
async def test_find_nearest_returns_none_when_far():
    smr = SMRMonuments()
    match = await smr.find_nearest(-9.99, 51.50, max_distance_m=100)
    assert match is None
