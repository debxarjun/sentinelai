from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.user import Role, User
from app.models.machine import Machine
from app.security import hash_password

ROLE_NAMES = ("administrator", "maintenance_manager", "technician", "viewer")
SIMULATED_MACHINES = (
    ("M-001", "Hydraulic Press A", "Hydraulic Press", "Assembly Line 1"),
    ("M-002", "CNC Mill B", "CNC Milling Machine", "Machining Bay"),
    ("M-003", "Conveyor Drive C", "Conveyor Drive", "Packaging Line"),
    ("M-004", "Air Compressor D", "Air Compressor", "Utilities Room"),
    ("M-005", "Pump Station E", "Centrifugal Pump", "Process Area"),
    ("M-006", "Cooling Fan F", "Industrial Fan", "Cooling Plant"),
)


def seed_roles_and_admin(database_session: Session) -> None:
    roles = {role.name: role for role in database_session.scalars(select(Role))}
    for role_name in ROLE_NAMES:
        if role_name not in roles:
            role = Role(name=role_name)
            database_session.add(role)
            roles[role_name] = role
    database_session.flush()

    settings = get_settings()
    if database_session.scalar(select(User).where(User.email == settings.bootstrap_admin_email)) is None:
        database_session.add(
            User(
                email=settings.bootstrap_admin_email,
                full_name="SentinelAI Administrator",
                password_hash=hash_password(settings.bootstrap_admin_password),
                roles=[roles["administrator"]],
            )
        )
    existing_codes = set(database_session.scalars(select(Machine.machine_code)))
    for machine_code, name, machine_type, location in SIMULATED_MACHINES:
        if machine_code not in existing_codes:
            database_session.add(
                Machine(
                    machine_code=machine_code,
                    name=name,
                    machine_type=machine_type,
                    location=location,
                    is_simulated=True,
                )
            )
    database_session.commit()
