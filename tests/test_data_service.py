from app.services.data_service import _hash_params


def test_hash_params_stable_and_order_insensitive():
    a = {"window": 50, "name": "sma"}
    b = {"name": "sma", "window": 50}
    ha = _hash_params(a)
    hb = _hash_params(b)
    assert isinstance(ha, str) and isinstance(hb, str)
    assert len(ha) == 32 and len(hb) == 32
    assert ha == hb

