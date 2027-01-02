"""SQLite database layer and realistic TCET seed data for TCET Pulse."""

from contextlib import contextmanager
import os
import sqlite3
from pathlib import Path
from typing import Iterator
from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
DEFAULT_DB_PATH = Path("/tmp/campus.db") if os.environ.get("VERCEL") else INSTANCE_DIR / "campus.db"
DB_PATH = Path(os.environ.get("TCET_PULSE_DB", DEFAULT_DB_PATH))


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection, commit/rollback atomically, and always close."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create all schema tables if missing and seed initial campus data once."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('student', 'admin')) DEFAULT 'student',
                department TEXT NOT NULL DEFAULT 'Computer Engineering',
                year TEXT NOT NULL DEFAULT 'SE',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS announcements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                author_id INTEGER,
                priority TEXT NOT NULL DEFAULT 'Normal',
                is_pinned INTEGER NOT NULL DEFAULT 0,
                event_date TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (author_id) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                event_date TEXT NOT NULL,
                event_time TEXT NOT NULL,
                venue TEXT NOT NULL,
                organizer TEXT NOT NULL,
                capacity INTEGER NOT NULL DEFAULT 100,
                registrations_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS event_registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(event_id, user_id),
                FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS facilities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                department TEXT NOT NULL,
                building TEXT NOT NULL,
                floor TEXT NOT NULL,
                room_number TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Open',
                timings TEXT NOT NULL,
                capacity INTEGER NOT NULL DEFAULT 40,
                description TEXT NOT NULL,
                map_x REAL NOT NULL,
                map_y REAL NOT NULL,
                zone TEXT NOT NULL,
                usage_score INTEGER NOT NULL DEFAULT 65
            );

            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tracking_code TEXT NOT NULL UNIQUE,
                user_id INTEGER,
                reporter_name TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                category TEXT NOT NULL,
                priority TEXT NOT NULL CHECK(priority IN ('Low', 'Medium', 'High', 'Critical')),
                urgency_score INTEGER NOT NULL DEFAULT 50,
                assigned_department TEXT NOT NULL,
                sla_hours INTEGER NOT NULL DEFAULT 48,
                matched_keywords TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK(status IN ('Pending', 'In Progress', 'Resolved')) DEFAULT 'Pending',
                resolution_note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS faqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                keywords TEXT NOT NULL,
                category TEXT NOT NULL,
                related_page TEXT NOT NULL DEFAULT '/assistant'
            );

            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                period_key TEXT NOT NULL,
                label TEXT NOT NULL,
                events_count INTEGER NOT NULL,
                engagement_score INTEGER NOT NULL,
                sort_order INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS hazards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                zone_or_code TEXT NOT NULL,
                title TEXT NOT NULL,
                severity TEXT NOT NULL CHECK(severity IN ('Warning', 'Critical')) DEFAULT 'Critical',
                hazard_type TEXT NOT NULL DEFAULT 'Fire / Smoke',
                map_x REAL NOT NULL,
                map_y REAL NOT NULL,
                radius REAL NOT NULL DEFAULT 68,
                is_active INTEGER NOT NULL DEFAULT 1,
                reported_by TEXT NOT NULL DEFAULT 'Campus Safety',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            """
        )

        # Only seed once when users table is empty
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            _seed_data(conn)


def _seed_data(conn: sqlite3.Connection) -> None:
    """Populate realistic TCET campus data across all tables."""
    # Users (1 admin + 2 students)
    admin_pw = generate_password_hash("Admin@2026")
    student_pw = generate_password_hash("Student@2026")
    conn.executemany(
        """
        INSERT INTO users (name, email, password_hash, role, department, year)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            ("Dr. Meera Deshmukh", "admin@tcetpulse.edu", admin_pw, "admin", "Administration", "Faculty"),
            ("Aarav Sharma", "student@tcetpulse.edu", student_pw, "student", "Computer Engineering", "SE"),
            ("Diya Nair", "diya.nair@tcetpulse.edu", student_pw, "student", "AI & DS", "TE"),
        ],
    )

    # Announcements
    conn.executemany(
        """
        INSERT INTO announcements (title, description, category, author_id, priority, is_pinned, event_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                "Semester Examination Schedule Published",
                "End-semester theory and practical timetables for FE, SE, TE, and BE branches are now live. Verify lab batches before Friday.",
                "Academic",
                1,
                "High",
                1,
                "2026-12-26",
            ),
            (
                "Central Library Extended Reading Hours",
                "During examination prep week, the 3rd-floor reading room and digital archive remain open from 8:00 AM to 9:30 PM.",
                "Campus",
                1,
                "Normal",
                1,
                "2026-12-25",
            ),
            (
                "Smart Campus Grievance SLA Upgraded",
                "Critical IT, electrical, and safety complaints are now auto-prioritized by TCET Pulse with a 4-hour response SLA.",
                "Update",
                1,
                "High",
                0,
                "2026-12-24",
            ),
            (
                "Annual Tech & Cultural Club Recruitments",
                "GDSC, CSI-TCET, Robotics Club, and Tarang Performing Arts are welcoming new student volunteers for the spring semester.",
                "Student Life",
                1,
                "Normal",
                0,
                "2026-12-22",
            ),
            (
                "AI & ML Lab Maintenance Window",
                "GPU workstations in Lab 304 will undergo CUDA driver upgrades this Sunday between 10:00 AM and 1:00 PM.",
                "Notice",
                1,
                "Normal",
                0,
                "2026-12-21",
            ),
            (
                "Zephyr & Multicon-W Paper Submissions Open",
                "Submit project abstracts for the annual technical conference. Shortlisted teams receive mentorship and lab credits.",
                "Academic",
                1,
                "Normal",
                0,
                "2026-12-20",
            ),
        ],
    )

    # Events
    conn.executemany(
        """
        INSERT INTO events (title, category, description, event_date, event_time, venue, organizer, capacity, registrations_count)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                "CodeSprint 24-Hour Hackathon",
                "Technical",
                "Build smart campus and AI solutions in teams of up to 4. Mentors from industry and faculty will evaluate working MVPs.",
                "2026-12-29",
                "09:00 AM",
                "Innovation Lab (Room 402)",
                "CSI-TCET & GDSC",
                120,
                84,
            ),
            (
                "AI & Flask Full-Stack Workshop",
                "Technical",
                "Hands-on bootcamp covering REST APIs, SQLite schemas, data analytics, and rule-based NLP classification with Python.",
                "2026-12-30",
                "02:00 PM",
                "Seminar Hall A",
                "AI & DS Department",
                150,
                112,
            ),
            (
                "Sojourn Cultural Evening",
                "Cultural",
                "Celebrate music, street dance, drama, and poetry performances curated by TCET's student cultural council.",
                "2027-01-03",
                "05:30 PM",
                "Main Auditorium",
                "Cultural Council",
                350,
                248,
            ),
            (
                "Inter-Department Futsal Cup",
                "Sports",
                "Five-a-side knockout tournament bringing together Computer, IT, AI&DS, EXTC, and Mechanical department squads.",
                "2027-01-05",
                "08:00 AM",
                "Campus Sports Ground",
                "Sports Committee",
                80,
                64,
            ),
            (
                "Open Mic & Acoustics Night",
                "Cultural",
                "Unplugged evening for student vocalists, stand-up comedians, storytellers, and indie acoustic bands.",
                "2027-01-07",
                "04:30 PM",
                "Open Amphitheatre",
                "Music & Literary Club",
                180,
                97,
            ),
            (
                "Smart Campus Ideathon",
                "Academic",
                "Pitch SIH-style problem statements on sustainability, campus safety, and student productivity directly to faculty judges.",
                "2027-01-09",
                "11:00 AM",
                "Conference Hall B",
                "E-Cell TCET",
                100,
                71,
            ),
            (
                "Annual Blitz Chess Championship",
                "Sports",
                "Swiss-format rapid chess competition open to all years. Trophies and certificates for top 3 finishers.",
                "2027-01-12",
                "01:30 PM",
                "Student Activity Room",
                "Chess Circle",
                64,
                42,
            ),
            (
                "Cloud & Cyber Defense Lab",
                "Technical",
                "Interactive capture-the-flag challenge covering web security, Linux hardening, and cloud deployment fundamentals.",
                "2027-01-15",
                "10:00 AM",
                "Cyber Security Lab (306)",
                "OWASP TCET",
                90,
                58,
            ),
        ],
    )

    # Pre-register sample student for 2 events
    conn.executemany(
        "INSERT INTO event_registrations (event_id, user_id) VALUES (?, ?)",
        [(1, 2), (2, 2), (3, 3)],
    )

    # Facilities & Departments with SVG map coordinates (viewBox 0 0 800 460)
    conn.executemany(
        """
        INSERT INTO facilities (code, name, type, department, building, floor, room_number, status, timings, capacity, description, map_x, map_y, zone, usage_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            ("ADMIN-G01", "Principal & Admin Office", "Office", "Administration", "Main Block", "Ground", "G-01", "Open", "09:00 AM – 05:30 PM", 30, "Central administration, student records, bonafide certificates, and official inquiries.", 185, 130, "North Wing", 74),
            ("AUD-G02", "Main Auditorium", "Hall", "Central", "Main Block", "Ground", "G-12", "Open", "08:00 AM – 08:00 PM", 450, "Flagship venue for convocations, hackathons, guest lectures, and cultural fests.", 415, 120, "Central Atrium", 86),
            ("CAN-G03", "Campus Canteen & Café", "Amenity", "Hospitality", "South Block", "Ground", "C-01", "Open", "07:30 AM – 07:00 PM", 180, "Quick meals, beverages, seating court, and student hangout hub.", 615, 345, "South Court", 94),
            ("SPT-G04", "Campus Sports Ground", "Sports", "Physical Education", "East Wing", "Ground", "SG-01", "Open", "06:30 AM – 07:30 PM", 300, "Multi-sport turf for football, futsal, volleyball, and outdoor campus events.", 645, 145, "East Wing", 79),
            ("COMP-101", "Computer Engineering Department", "Department", "Computer Engineering", "Academic Block A", "Floor 1", "101", "Open", "08:30 AM – 05:30 PM", 60, "HOD cabin, faculty rooms, project notice board, and departmental coordination desk.", 175, 250, "West Wing", 88),
            ("SEM-102", "Seminar Hall A", "Hall", "Central", "Academic Block A", "Floor 1", "114", "Busy", "08:30 AM – 06:30 PM", 150, "Smart projector hall equipped with surround audio for workshops and expert talks.", 365, 240, "Central Atrium", 82),
            ("IT-201", "Information Technology Department", "Department", "IT", "Academic Block A", "Floor 2", "201", "Open", "08:30 AM – 05:30 PM", 60, "Department office, faculty cubicles, and student mentoring center.", 175, 250, "West Wing", 81),
            ("LAB-204", "Full-Stack Web & Cloud Lab", "Lab", "Computer Engineering", "Academic Block B", "Floor 2", "204", "Open", "08:30 AM – 06:00 PM", 64, "High-speed systems with Python, Docker, Git, and modern web tooling.", 480, 240, "East Wing", 91),
            ("AIDS-301", "AI & Data Science Department", "Department", "AI & DS", "Academic Block B", "Floor 3", "301", "Open", "08:30 AM – 05:30 PM", 50, "Faculty hub for machine learning research, SIH mentoring, and analytics projects.", 480, 240, "East Wing", 85),
            ("LIB-302", "Central Library & Reading Room", "Amenity", "Central", "Main Block", "Floor 3", "302", "Open", "08:00 AM – 09:30 PM", 220, "Engineering textbooks, IEEE journals, silent study zones, and digital PC stations.", 395, 115, "Central Atrium", 92),
            ("LAB-304", "AI & GPU Innovation Lab", "Lab", "AI & DS", "Academic Block B", "Floor 3", "304", "Maintenance", "09:00 AM – 06:00 PM", 40, "RTX workstation cluster for deep learning, computer vision, and NLP research.", 560, 255, "East Wing", 77),
            ("LAB-306", "Cyber Security Lab", "Lab", "IT", "Academic Block B", "Floor 3", "306", "Open", "09:00 AM – 05:30 PM", 48, "Network defense testbed, Linux virtual labs, and ethical hacking sandbox.", 460, 325, "South Court", 72),
            ("INNOV-402", "Innovation & Robotics Lab", "Lab", "Central", "Academic Block A", "Floor 4", "402", "Open", "09:00 AM – 07:00 PM", 75, "Maker space with IoT kits, 3D printer, soldering bays, and hackathon desks.", 215, 345, "West Wing", 89),
            ("CONF-405", "Conference Hall B", "Hall", "Administration", "Main Block", "Floor 4", "405", "Open", "09:00 AM – 06:00 PM", 100, "Executive hall for ideathons, faculty reviews, and placement briefings.", 295, 130, "North Wing", 68),
            ("EXAM-408", "Examination & Control Cell", "Office", "Administration", "Main Block", "Floor 4", "408", "Open", "09:30 AM – 05:00 PM", 25, "Hall tickets, marksheets, revaluation queries, and timetable notices.", 165, 145, "North Wing", 63),
            ("ACT-501", "Student Activity Room", "Amenity", "Student Council", "South Block", "Floor 5", "501", "Open", "09:00 AM – 07:30 PM", 90, "Indoor games, chess boards, club meeting tables, and cultural rehearsal space.", 355, 355, "South Court", 76),
            ("EXTC-504", "EXTC & VLSI Lab", "Lab", "EXTC", "Academic Block B", "Floor 5", "504", "Open", "08:30 AM – 05:30 PM", 52, "Oscilloscopes, FPGA kits, microcontroller benches, and signal analyzers.", 580, 210, "East Wing", 70),
            ("AMPH-G05", "Open Amphitheatre", "Hall", "Student Council", "South Block", "Ground", "OA-01", "Open", "08:00 AM – 08:30 PM", 250, "Open-air stage for acoustic nights, club orientations, and informal assemblies.", 515, 365, "South Court", 80),
        ],
    )

    # Seed realistic complaints across categories, priorities, statuses, and recent dates
    conn.executemany(
        """
        INSERT INTO complaints (
            tracking_code, user_id, reporter_name, title, description, location,
            category, priority, urgency_score, assigned_department, sla_hours,
            matched_keywords, status, resolution_note, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            ("TCET-101", 2, "Aarav Sharma", "Projector flickering in Seminar Hall A", "The ceiling projector keeps turning off every 5 minutes during lectures and HDMI signal drops out.", "Seminar Hall A (Room 114)", "IT & Equipment", "High", 80, "IT Infrastructure Cell", 12, "projector, hdmi, flickering", "In Progress", "Technician inspecting lamp and HDMI splitter.", "2026-12-26 09:30:00", "2026-12-26 11:15:00"),
            ("TCET-102", 3, "Diya Nair", "Short circuit spark near switchboard", "There is a faint burning smell and intermittent spark from the side power socket in Lab 204.", "Full-Stack Lab 204", "Safety", "Critical", 98, "Campus Security & Maintenance", 4, "spark, short circuit, burning", "In Progress", "Breaker isolated immediately; electrician dispatched.", "2026-12-26 08:15:00", "2026-12-26 09:00:00"),
            ("TCET-103", 2, "Aarav Sharma", "Campus Wi-Fi very slow on 3rd floor", "Library reading room Wi-Fi keeps disconnecting during online assignments and downloads fail.", "Central Library (302)", "Network & Wi-Fi", "High", 76, "IT Infrastructure Cell", 12, "wi-fi, slow, disconnecting", "Pending", "", "2026-12-25 14:20:00", "2026-12-25 14:20:00"),
            ("TCET-104", 3, "Diya Nair", "AC not cooling in Lab 304", "Two split AC units in the AI & GPU Innovation Lab are blowing warm air causing workstations to overheat.", "AI Lab 304", "Electrical", "High", 78, "Electrical Maintenance", 12, "ac, cooling, overheat", "Pending", "", "2026-12-25 11:05:00", "2026-12-25 11:05:00"),
            ("TCET-105", 2, "Aarav Sharma", "Water purifier empty near West Wing", "Drinking water cooler on Floor 2 near IT Department has very low pressure and no chilled water.", "Academic Block A Floor 2", "Water & Sanitation", "Medium", 62, "Housekeeping & Facilities", 24, "water, purifier, cooler", "Resolved", "Filter cartridge replaced and tank refilled.", "2026-12-24 10:40:00", "2026-12-24 16:30:00"),
            ("TCET-106", 3, "Diya Nair", "Washroom cleanliness issue Floor 1", "Floor 1 corridor washroom needs restocking of soap and immediate cleaning after peak lecture hours.", "Academic Block A Floor 1", "Cleanliness", "Medium", 58, "Housekeeping & Facilities", 24, "washroom, cleanliness, cleaning", "Resolved", "Deep cleaning completed and supplies restocked.", "2026-12-24 09:10:00", "2026-12-24 13:25:00"),
            ("TCET-107", 2, "Aarav Sharma", "Broken desk chair in Room 101", "One student chair in the back row of Room 101 has a loose backrest bolt and wobbles dangerously.", "Computer Dept Room 101", "Infrastructure", "Medium", 55, "Civil & Carpentry Team", 36, "broken, chair, desk", "Resolved", "Replaced damaged chair with reserve unit.", "2026-12-23 15:00:00", "2026-12-24 10:00:00"),
            ("TCET-108", 3, "Diya Nair", "Microphone static noise in Auditorium", "Wireless collar mic 2 produces crackling feedback whenever someone moves across the stage.", "Main Auditorium (G-12)", "IT & Equipment", "Medium", 60, "IT Infrastructure Cell", 24, "microphone, noise, feedback", "Pending", "", "2026-12-23 12:30:00", "2026-12-23 12:30:00"),
            ("TCET-109", 2, "Aarav Sharma", "Canteen queue congestion during lunch", "Long waiting lines at the main token counter between 12:30 PM and 1:30 PM; extra billing counter suggested.", "Campus Canteen (C-01)", "Canteen & Food", "Low", 38, "Hospitality Committee", 72, "canteen, queue, lunch", "Pending", "", "2026-12-22 13:10:00", "2026-12-22 13:10:00"),
            ("TCET-110", 3, "Diya Nair", "Dustbin overflowing outside Activity Room", "Waste bin near Student Activity Room staircase is full after club meetup and needs clearing.", "Student Activity Room (501)", "Cleanliness", "Low", 42, "Housekeeping & Facilities", 48, "dustbin, overflowing, waste", "Resolved", "Bin emptied and additional bin placed nearby.", "2026-12-22 10:15:00", "2026-12-22 15:40:00"),
            ("TCET-111", 2, "Aarav Sharma", "PC #14 unable to boot in Lab 204", "Desktop system 14 shows a disk read error on startup and students cannot run Python notebooks.", "Full-Stack Lab 204", "IT & Equipment", "Medium", 64, "IT Infrastructure Cell", 24, "pc, boot, error", "Resolved", "OS image restored and tested with Jupyter/Flask.", "2026-12-21 11:45:00", "2026-12-21 17:10:00"),
            ("TCET-112", 3, "Diya Nair", "Hallway tube lights dim in Block B", "Two LED tube lights on the Floor 5 staircase landing are flickering and making the corridor dim at dusk.", "Academic Block B Floor 5", "Electrical", "Medium", 60, "Electrical Maintenance", 24, "lights, flickering, tube", "Resolved", "Both LED battens replaced by maintenance team.", "2026-12-20 17:00:00", "2026-12-21 09:50:00"),
            ("TCET-113", 2, "Aarav Sharma", "LAN cable ports loose in Cyber Lab", "Three Ethernet jacks along row B drop packets intermittently during lab practical exams.", "Cyber Security Lab (306)", "Network & Wi-Fi", "High", 74, "IT Infrastructure Cell", 12, "lan, ethernet, drop", "Resolved", "Keystone jacks re-crimped and verified at 1 Gbps.", "2026-12-19 14:15:00", "2026-12-20 11:00:00"),
            ("TCET-114", 3, "Diya Nair", "Notice board glass latch loose", "The sliding glass lock on the Ground Floor academic notice board does not latch securely.", "Main Block Ground Floor", "Infrastructure", "Low", 35, "Civil & Carpentry Team", 72, "glass, latch, board", "Resolved", "Replacement latch fitted by carpentry staff.", "2026-12-18 10:20:00", "2026-12-19 15:00:00"),
        ],
    )

    # FAQs for TCET AI Assistant
    conn.executemany(
        """
        INSERT INTO faqs (question, answer, keywords, category, related_page)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (
                "How do I report a broken projector or campus issue?",
                "Open the Smart Grievance page from the sidebar, enter a short title, description, and location. Our Python Intelligence Engine automatically predicts the category, urgency score, priority, and responsible department before saving your ticket with a tracking ID like TCET-115.",
                "report broken projector grievance complaint issue submit track",
                "Grievance",
                "/grievance",
            ),
            (
                "How does the automatic priority classification work?",
                "The backend runs `intelligence/classifier.py`, which tokenizes your complaint text, checks weighted keyword dictionaries across 8 categories (Safety, Electrical, IT & Equipment, Network & Wi-Fi, Water & Sanitation, Cleanliness, Infrastructure, Canteen & Food), adds urgency modifiers (like 'spark', 'exam', 'overheat', 'flooding'), and assigns a priority plus SLA window.",
                "priority classification nlp intelligence engine python algorithm how",
                "Intelligence",
                "/intelligence",
            ),
            (
                "Where can I get bonafide certificates or exam hall tickets?",
                "For bonafide certificates and general student records, visit the Principal & Admin Office (Main Block, Ground Floor, Room G-01, 9:00 AM–5:30 PM). For hall tickets and marksheets, visit the Examination & Control Cell (Main Block, Floor 4, Room 408).",
                "bonafide certificate hall ticket marksheet exam office admin",
                "Administration",
                "/navigator",
            ),
            (
                "What are the Central Library timings?",
                "The Central Library & Reading Room (Main Block, Floor 3, Room 302) is open from 8:00 AM to 9:30 PM during examination preparation weeks, with IEEE digital terminals and silent reading bays.",
                "library timing hours open reading room books",
                "Amenities",
                "/navigator",
            ),
            (
                "How do I register for upcoming campus events?",
                "Head to Campus Connect, filter events by Technical, Cultural, Sports, or Academic, click View Details on any event card, and press Register Interest. Sign in with your student account to persist your seat registration in SQLite.",
                "register event hackathon workshop rsvp join connect",
                "Events",
                "/connect",
            ),
            (
                "Can I test Admin features like resolving complaints?",
                "Yes! Click the profile menu or Sign In button in the top-right corner and choose the Demo Admin quick-fill (`admin@tcetpulse.edu` / `Admin@2026`). Admin access lets you publish announcements, add events, update complaint statuses, and attach resolution notes.",
                "admin login demo account credentials role password resolve",
                "Account",
                "/",
            ),
        ],
    )

    # Historical activity chart series
    activity_rows = [
        # 7 days
        ("7d", "Mon", 18, 52, 1),
        ("7d", "Tue", 26, 61, 2),
        ("7d", "Wed", 22, 58, 3),
        ("7d", "Thu", 35, 74, 4),
        ("7d", "Fri", 31, 69, 5),
        ("7d", "Sat", 42, 83, 6),
        ("7d", "Sun", 38, 79, 7),
        # 4 weeks
        ("4w", "Week 1", 65, 58, 1),
        ("4w", "Week 2", 82, 71, 2),
        ("4w", "Week 3", 76, 68, 3),
        ("4w", "Week 4", 104, 88, 4),
        # 6 months
        ("6m", "Jul", 55, 49, 1),
        ("6m", "Aug", 70, 62, 2),
        ("6m", "Sep", 64, 59, 3),
        ("6m", "Oct", 88, 74, 4),
        ("6m", "Nov", 96, 82, 5),
        ("6m", "Dec", 112, 91, 6),
    ]
    conn.executemany(
        """
        INSERT INTO activity_logs (period_key, label, events_count, engagement_score, sort_order)
        VALUES (?, ?, ?, ?, ?)
        """,
        activity_rows,
    )
