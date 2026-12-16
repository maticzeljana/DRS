from backend.infra.security.passwords import hash_password, verify_password


def test_hash_is_not_plaintext():
    assert "Lozinka123" not in hash_password("Lozinka123")


def test_verify_accepts_correct_and_rejects_wrong_password():
    hashed = hash_password("Lozinka123")
    assert verify_password(hashed, "Lozinka123") is True
    assert verify_password(hashed, "lozinka123") is False
    assert verify_password(hashed, "") is False


def test_same_password_gets_different_hashes():
    assert hash_password("Lozinka123") != hash_password("Lozinka123")
