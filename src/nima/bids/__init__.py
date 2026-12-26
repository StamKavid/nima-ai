"""Find open tenders, read what they ask for, and draft a bid file for a person to finish."""


class BidError(ValueError):
    """A fixed reason that never repeats source text, company data or a private path."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)
