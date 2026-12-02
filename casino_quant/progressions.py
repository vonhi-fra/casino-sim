from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

MAX_DOUBLINGS = 1000


class Progression(ABC):
    name: str

    def initial_state(self, n: int) -> np.ndarray:
        return np.zeros(n, dtype=np.int64)

    @abstractmethod
    def multiplier(self, state: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    @abstractmethod
    def next_state(self, state: np.ndarray, sign: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def update(self, state: np.ndarray, sign: np.ndarray, active: np.ndarray) -> np.ndarray:
        return np.where(active, self.next_state(state, sign), state)


class Flat(Progression):
    name = "Flat"

    def multiplier(self, state: np.ndarray) -> np.ndarray:
        return np.ones(state.shape, dtype=float)

    def next_state(self, state: np.ndarray, sign: np.ndarray) -> np.ndarray:
        return state


class Martingale(Progression):
    name = "Martingale"

    def multiplier(self, state: np.ndarray) -> np.ndarray:
        return np.ldexp(1.0, np.minimum(state, MAX_DOUBLINGS))

    def next_state(self, state: np.ndarray, sign: np.ndarray) -> np.ndarray:
        return np.where(sign < 0, state + 1, np.where(sign > 0, 0, state))


class DAlembert(Progression):
    name = "D'Alembert"

    def multiplier(self, state: np.ndarray) -> np.ndarray:
        return (state + 1).astype(float)

    def next_state(self, state: np.ndarray, sign: np.ndarray) -> np.ndarray:
        return np.where(sign < 0, state + 1, np.where(sign > 0, np.maximum(state - 1, 0), state))


class Fibonacci(Progression):
    name = "Fibonacci"

    def __init__(self, length: int = 1400) -> None:
        values = np.ones(length, dtype=float)
        for i in range(2, length):
            values[i] = values[i - 1] + values[i - 2]
        self.values = values

    def multiplier(self, state: np.ndarray) -> np.ndarray:
        return self.values[np.minimum(state, len(self.values) - 1)]

    def next_state(self, state: np.ndarray, sign: np.ndarray) -> np.ndarray:
        return np.where(sign < 0, state + 1, np.where(sign > 0, np.maximum(state - 2, 0), state))


def standard_progressions() -> list[Progression]:
    return [Flat(), Martingale(), DAlembert(), Fibonacci()]
