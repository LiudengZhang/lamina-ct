import numpy as np

from lamina.stretch import warning


def test_position_and_scale():
    y, x = np.mgrid[:160, :160]
    p = np.stack([x, y, x * 0], axis=-1).astype(float)
    assert warning(p, (32, 32)) is None
    p[25:55, 130:, 2] = x[25:55, 130:] * 2
    a = warning(p, (20, 20))
    assert a and a == warning(p * 4 + 100, (20, 20))
