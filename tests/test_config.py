import random

import numpy as np

from src import config


def test_root_contains_project_files():
    assert (config.ROOT / "project.md").exists()
    assert config.DATA_DIR == config.ROOT / "data"


def test_set_seed_is_reproducible():
    config.set_seed(42)
    a = (random.random(), np.random.rand())
    config.set_seed(42)
    b = (random.random(), np.random.rand())
    assert a == b
