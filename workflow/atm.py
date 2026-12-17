"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        Backtracks to fewer notes from this tray if the rest of the chain cannot dispense the remainder.
        Raise CannotDispenseError if the chain cannot make the amount.
        """
        if amount < 0:
            raise CannotDispenseError(f"Cannot dispense negative amount: {amount}")
        if amount == 0:
            return {}

        max_take = min(self.count, amount // self.denomination)
        for take in range(max_take, -1, -1):
            remainder = amount - take * self.denomination
            if remainder == 0:
                return {self.denomination: take} if take > 0 else {}
            if self.next is not None:
                try:
                    sub_plan = self.next.plan(remainder)
                except CannotDispenseError:
                    continue
                result: dict[int, int] = {}
                if take > 0:
                    result[self.denomination] = take
                result.update(sub_plan)
                return result

        raise CannotDispenseError(f"Cannot dispense amount {amount}")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays: list[Tray] = [
            Tray(denomination, count)
            for denomination, count in sorted(cash.items(), reverse=True)
        ]
        self._head: Tray | None = self._trays[0] if self._trays else None
        for current_tray, next_tray in zip(self._trays, self._trays[1:]):
            current_tray.set_next(next_tray)
        self._trays_by_denomination: dict[int, Tray] = {
            tray.denomination: tray for tray in self._trays
        }

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays)

    def notes(self) -> dict[int, int]:
        return {tray.denomination: tray.count for tray in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance:
            raise InsufficientFundsError(f"Requested {amount}, but balance is {self.balance}")
        if self._head is None:
            raise CannotDispenseError(f"Cannot dispense amount {amount}")

        dispense_plan = self._head.plan(amount)
        for denomination, count in dispense_plan.items():
            self._trays_by_denomination[denomination].count -= count
        return dispense_plan
