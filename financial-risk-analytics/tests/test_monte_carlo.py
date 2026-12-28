import numpy as np
import pandas as pd
import pytest

from monte_carlo import monte_carlo_simulation


def test_simulation_shape_and_initial_value():
    paths, metrics = monte_carlo_simulation(
        pd.Series([0.01, -0.005, 0.002, 0.003]), horizon_days=20,
        simulations=500, initial_value=5000, seed=7,
    )
    assert paths.shape == (500, 21)
    assert (paths.iloc[:, 0] == 5000).all()
    assert np.isfinite(paths.to_numpy()).all()
    assert 0 <= metrics["probability_of_loss"] <= 1


def test_simulation_is_reproducible():
    returns = pd.Series([0.01, -0.01, 0.02, -0.005])
    first, _ = monte_carlo_simulation(returns, 10, 200, seed=123)
    second, _ = monte_carlo_simulation(returns, 10, 200, seed=123)
    pd.testing.assert_frame_equal(first, second)


@pytest.mark.parametrize("kwargs", [
    {"horizon_days": 0}, {"simulations": 50}, {"initial_value": 0},
])
def test_invalid_settings_raise(kwargs):
    with pytest.raises(ValueError):
        monte_carlo_simulation(pd.Series([0.01, -0.01, 0.02]), **kwargs)
