from tests.factories import create_user, create_event, create_booking

def test_create_user_works(db_session):
    db = db_session()
    user = create_user(db)
    assert user.id is not None
    assert user.email is not None

def test_create_event_works(db_session):
    db = db_session()
    event = create_event(db)
    assert event.id is not None
    assert event.seats_available > 0

def test_create_booking_works(db_session):
    db = db_session()
    user = create_user(db)
    event = create_event(db)
    booking = create_booking(db, user_id=user.id, event_id=event.id)
    assert booking.id is not None