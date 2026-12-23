class FakeUserRepository:

    def __init__(self, users=None):
        self.users = {user.id: user for user in (users or [])}

    def get_by_email(self, email: str):
        for user in self.users.values():
            if user.email == email:
                return user

        return None

    def get_by_id(self, user_id: int):
        return self.users.get(user_id)
