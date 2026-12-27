class InvalidStatusTransition(Exception):
    def __init__(self, current: str, new: str) -> None:
        self.current = current
        self.new = new
        super().__init__(f"Visit status cannot change from '{current}' to '{new}'.")
