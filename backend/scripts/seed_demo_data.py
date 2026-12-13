import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User
from app.models.event import Event
from app.models.booking import Booking


def seed():
    db = SessionLocal()
    now = datetime.now(timezone.utc)

    try:
        # --- Users ---
        admin = User(
            name="Admin User",
            email="admin@example.com",
            password_hash=hash_password("AdminPass123"),
            role="admin",
        )
        priya = User(
            name="Priya Sharma",
            email="priya@example.com",
            password_hash=hash_password("UserPass123"),
            role="user",
        )
        rahul = User(
            name="Rahul Verma",
            email="rahul@example.com",
            password_hash=hash_password("UserPass123"),
            role="user",
        )

        for u in (admin, priya, rahul):
            existing = db.query(User).filter(User.email == u.email).first()
            if existing:
                print(f"Skipping existing user {u.email}")
            else:
                db.add(u)
        db.commit()

        admin = db.query(User).filter(User.email == "admin@example.com").first()
        priya = db.query(User).filter(User.email == "priya@example.com").first()
        rahul = db.query(User).filter(User.email == "rahul@example.com").first()

        # --- Events ---
        def make_event(**kwargs):
            code = kwargs["event_code"]
            existing = db.query(Event).filter(Event.event_code == code).first()
            if existing:
                print(f"Skipping existing event {code}")
                return existing
            e = Event(created_by=admin.id, created_at=now, **kwargs)
            db.add(e)
            db.commit()
            db.refresh(e)
            return e

        tech_conf = make_event(
            event_code="EVT-TECH01",
            name="Tech Conference 2026",
            venue="Grand Convention Center",
            category="conference",
            event_date=now + timedelta(days=20),
            ticket_price=500,
            seats_available=100,
        )
        music_fest = make_event(
            event_code="EVT-MUSIC01",
            name="Summer Music Festival",
            venue="Riverside Arena",
            category="music",
            event_date=now + timedelta(days=45),
            ticket_price=1200,
            seats_available=50,
        )
        standup = make_event(
            event_code="EVT-COMEDY01",
            name="Stand-Up Comedy Night",
            venue="The Laugh Factory",
            category="theatre",
            event_date=now + timedelta(days=5),
            ticket_price=300,
            seats_available=3,  # nearly sold out, good for screenshot
        )
        sold_out = make_event(
            event_code="EVT-SPORT01",
            name="City Marathon Finish Line Gala",
            venue="Central Stadium",
            category="sports",
            event_date=now + timedelta(days=15),
            ticket_price=0,  # free event
            seats_available=0,  # sold out, for Book-disabled screenshot
        )
        past_event = make_event(
            event_code="EVT-PAST01",
            name="New Year Kickoff Party",
            venue="Skyline Rooftop",
            category="theatre",
            event_date=now - timedelta(days=2),  # already started
            ticket_price=800,
            seats_available=20,
        )

        # --- Bookings ---
        def make_booking(user, event, tickets, status="confirmed", booked_days_ago=1):
            existing = db.query(Booking).filter(
                Booking.user_id == user.id, Booking.event_id == event.id
            ).first()
            if existing:
                print(f"Skipping existing booking for {user.email} on {event.event_code}")
                return
            b = Booking(
                user_id=user.id,
                event_id=event.id,
                tickets=tickets,
                total_price=event.ticket_price * tickets,
                booked_at=now - timedelta(days=booked_days_ago),
                status=status,
                cancelled_at=now if status == "cancelled" else None,
            )
            db.add(b)
            db.commit()

        make_booking(priya, tech_conf, 2)
        make_booking(priya, music_fest, 1, status="cancelled", booked_days_ago=3)
        make_booking(rahul, standup, 1)
        make_booking(rahul, past_event, 1, booked_days_ago=10)

        print("\nSeed data created:")
        print("  Admin login:  admin@example.com / AdminPass123")
        print("  User login:   priya@example.com / UserPass123")
        print("  User login:   rahul@example.com / UserPass123")

    finally:
        db.close()


if __name__ == "__main__":
    seed()