from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pytest

from clepsydrion_certified.zeros import ZeroSet, find_zeros


@pytest.fixture(scope="session")
def zeros_8000() -> ZeroSet:
    return find_zeros(8000.0)


@pytest.fixture(scope="session")
def gammas_8000(zeros_8000: ZeroSet) -> npt.NDArray[np.float64]:
    out: npt.NDArray[np.float64] = np.asarray(zeros_8000.gammas, dtype=np.float64)
    return out
