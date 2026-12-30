from ui import auth


def test_register_and_login():
    user = auth.create_user("Alice Example", "alice@example.com", "password123")
    assert user["name"] == "Alice Example"
    assert user["email"] == "alice@example.com"
    assert not auth.user_exists("nobody@example.com")
    assert auth.user_exists("alice@example.com")

    assert auth.authenticate("alice@example.com", "wrong") is None
    logged_in = auth.authenticate("ALICE@example.com", "password123")
    assert logged_in is not None
    assert logged_in["id"] == user["id"]


def test_duplicate_email_rejected():
    auth.create_user("Alice", "alice@example.com", "password123")
    try:
        auth.create_user("Alice Two", "alice@example.com", "password123")
    except auth.AuthError as exc:
        assert "already" in str(exc).lower()
    else:
        raise AssertionError("Duplicate email should be rejected")


def test_password_validation():
    try:
        auth.create_user("Bob", "bob@example.com", "short")
    except auth.AuthError:
        pass
    else:
        raise AssertionError("Short password should be rejected")

    try:
        auth.create_user("Bob", "not-an-email", "password123")
    except auth.AuthError:
        pass
    else:
        raise AssertionError("Invalid email should be rejected")


def test_no_plaintext_password_in_db():
    auth.create_user("Carol", "carol@example.com", "password123")
    import sqlite3

    connection = sqlite3.connect(auth.db_path())
    row = connection.execute("SELECT password_hash, password_salt FROM users").fetchone()
    connection.close()
    assert row is not None
    assert "password123" not in row[0]
    assert len(row[1]) == 32


def test_question_history_isolation():
    alice = auth.create_user("Alice", "alice@example.com", "password123")
    bob = auth.create_user("Bob", "bob@example.com", "password123")
    auth.save_question(alice["id"], "What is RAG?", "Answer A", [{"source": "a.pdf", "page": 0}])
    auth.save_question(bob["id"], "What is BGE?", "Answer B", [{"source": "b.pdf", "page": 1}])

    alice_history = auth.list_questions(alice["id"])
    bob_history = auth.list_questions(bob["id"])
    assert len(alice_history) == 1 and len(bob_history) == 1
    assert alice_history[0]["question"] == "What is RAG?"
    assert bob_history[0]["question"] == "What is BGE?"

    alice_id = alice_history[0]["id"]
    assert auth.delete_question(bob["id"], alice_id) is False
    assert len(auth.list_questions(alice["id"])) == 1


def test_search_and_clear_history():
    user = auth.create_user("Alice", "alice@example.com", "password123")
    auth.save_question(user["id"], "Alpha question", "Beta answer", [])
    auth.save_question(user["id"], "Gamma question", "Delta answer", [])
    assert len(auth.list_questions(user["id"], search="Beta")) == 1
    assert auth.clear_questions(user["id"]) == 2
    assert auth.list_questions(user["id"]) == []