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
        Raise CannotDispenseError if the chain cannot make the amount.
        The tray first tries as many of its own notes as possible; if the rest of the chain cannot
        make the remainder, it tries one note fewer, and so on (so 60 = 20 + 20 + 20, not 50 + ?).
        """
        if amount < 0:
            raise ValueError("amount cannot be negative")
        if amount == 0:
            return {}
        most = min(self.count, amount // self.denomination)
        for notes in range(most, -1, -1):
            rest = amount - notes * self.denomination
            mine = {self.denomination: notes} if notes else {}
            if rest == 0:
                return mine
            if self.next is None:
                continue
            try:
                return {**mine, **self.next.plan(rest)}
            except CannotDispenseError:
                continue
        raise CannotDispenseError(f"{amount} cannot be made from the notes left")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays: list[Tray] = [Tray(d, c) for d, c in sorted(cash.items(), reverse=True)]
        self._head: Tray | None = self._trays[0] if self._trays else None
        for current, following in zip(self._trays, self._trays[1:]):
            current.set_next(following)

    @property
    def balance(self) -> int:
        return sum(t.denomination * t.count for t in self._trays)

    def notes(self) -> dict[int, int]:
        return {t.denomination: t.count for t in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ValueError("amount must be a positive integer")
        if amount > self.balance:
            raise InsufficientFundsError(f"the ATM holds {self.balance}, requested {amount}")
        if self._head is None:
            raise CannotDispenseError("the ATM has no trays")
        plan = self._head.plan(amount)  # raises before anything is taken out
        for tray in self._trays:
            tray.count -= plan.get(tray.denomination, 0)
        return plan
