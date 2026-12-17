from pwdlib import PasswordHash

password_hasher = PasswordHash.recommended()


def hash_password(plain_password: str) -> str:
  return password_hasher.hash(plain_password)


def verify_and_upgrade_password(
    plain_password: str, stored_hash: str
) -> tuple[bool, str | None]:
  """Returns (is_valid, new_hash_if_rehash_needed)."""
  return password_hasher.verify_and_update(plain_password, stored_hash)