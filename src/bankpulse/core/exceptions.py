class BankPulseError(Exception):
    #Base class for application business errors.
    ...

class NotFoundError(BankPulseError):
    #A requested record does not exist.
    ...

class ConflictError(BankPulseError):
    #An operation conflicts with existing data.
    ...

class InvalidReferenceError(BankPulseError):
    #Input refers to a related record that does not exist.
    ...