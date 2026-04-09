from app.utils.distance import haversine_distance_m


def test_haversine_zero_distance():
    assert haversine_distance_m(35.0, 135.0, 35.0, 135.0) == 0


def test_haversine_reasonable_distance():
    # 約111m (緯度差0.001度)
    dist = haversine_distance_m(35.0, 135.0, 35.001, 135.0)
    assert 100 <= dist <= 130
