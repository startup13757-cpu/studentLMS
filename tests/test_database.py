from app import database

def test_init_db():
    # should not raise
    database.init_db(reset=True)
    user = database.get_user("ATAL")
    assert user is not None
    assert user["role"] == "admin"
