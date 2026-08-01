from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import AdminClient, CurrentUser, require_patient_access
from app.models import Role
from app.database.supabase import fetch_one_or_none
from app.repositories.base import SupabaseRepository
from app.schemas.appointments import AppointmentCreate, AppointmentRead, AppointmentUpdate
from app.schemas.common import Message
from app.services.google_calendar_url import with_google_calendar_url
from app.services.line_notifications import queue_appointment_created, queue_appointment_updated
from app.services.legacy_health import (
    create_legacy_appointment,
    delete_legacy_appointment,
    get_legacy_appointment,
    list_legacy_appointments,
    update_legacy_appointment,
    uses_legacy_schema,
)

router = APIRouter()


def _line_recipient_id(admin, current_user, patient_id: str) -> str | None:
    if not uses_legacy_schema(current_user):
        return patient_id
    if str(current_user.profile.get("database_id")) == str(patient_id):
        return current_user.id
    legacy_user = fetch_one_or_none(
        admin.table("Users").select("auth_user_id").eq("id", patient_id)
    )
    return str(legacy_user["auth_user_id"]) if legacy_user and legacy_user.get("auth_user_id") else None


def _queue_line_safely(callback, admin, appointment: dict, current_user) -> None:
    recipient_id = _line_recipient_id(
        admin, current_user, str(appointment["patient_id"])
    )
    if not recipient_id:
        return
    try:
        callback(admin, appointment | {"patient_id": recipient_id})
    except Exception:
        # Notification delivery must never make appointment persistence fail.
        pass


def resolve_patient_id(current_user: CurrentUser, requested_id: str | None) -> str:
    if requested_id:
        return requested_id
    if current_user.role != Role.PATIENT:
        raise HTTPException(status_code=422, detail="patient_id is required")
    return current_user.id


@router.get("", response_model=list[AppointmentRead])
def list_appointments(
    admin: AdminClient,
    current_user: CurrentUser,
    patient_id: str | None = Query(default=None),
):
    target_id = resolve_patient_id(current_user, patient_id)
    if uses_legacy_schema(current_user):
        return [
            with_google_calendar_url(appointment)
            for appointment in list_legacy_appointments(admin, current_user, target_id)
        ]
    require_patient_access(admin, current_user, target_id)
    return [
        with_google_calendar_url(appointment)
        for appointment in SupabaseRepository(admin, "appointments").list_by(
            "patient_id", target_id, "appointment_date"
        )
    ]


@router.post("", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
def create_appointment(payload: AppointmentCreate, admin: AdminClient, current_user: CurrentUser):
    target_id = resolve_patient_id(current_user, payload.patient_id)
    if uses_legacy_schema(current_user):
        data = payload.model_dump(exclude={"patient_id"}, mode="json")
        appointment = create_legacy_appointment(admin, current_user, data, target_id)
        _queue_line_safely(queue_appointment_created, admin, appointment, current_user)
        return with_google_calendar_url(appointment)
    require_patient_access(admin, current_user, target_id, "appointment")
    data = payload.model_dump(exclude={"patient_id"}, mode="json") | {"patient_id": target_id}
    appointment = SupabaseRepository(admin, "appointments").create(data)
    _queue_line_safely(queue_appointment_created, admin, appointment, current_user)
    return with_google_calendar_url(appointment)


@router.get("/{appointment_id}", response_model=AppointmentRead)
def get_appointment(appointment_id: str, admin: AdminClient, current_user: CurrentUser):
    if uses_legacy_schema(current_user):
        return with_google_calendar_url(
            get_legacy_appointment(admin, current_user, appointment_id)
        )
    appointment = SupabaseRepository(admin, "appointments").get(appointment_id)
    require_patient_access(admin, current_user, appointment["patient_id"])
    return with_google_calendar_url(appointment)


@router.patch("/{appointment_id}", response_model=AppointmentRead)
def update_appointment(
    appointment_id: str,
    payload: AppointmentUpdate,
    admin: AdminClient,
    current_user: CurrentUser,
):
    if uses_legacy_schema(current_user):
        appointment = update_legacy_appointment(
            admin,
            current_user,
            appointment_id,
            payload.model_dump(exclude_unset=True, mode="json"),
        )
        _queue_line_safely(queue_appointment_updated, admin, appointment, current_user)
        return with_google_calendar_url(appointment)
    repository = SupabaseRepository(admin, "appointments")
    appointment = repository.get(appointment_id)
    require_patient_access(admin, current_user, appointment["patient_id"], "appointment")
    updated = repository.update(appointment_id, payload.model_dump(exclude_unset=True, mode="json"))
    _queue_line_safely(queue_appointment_updated, admin, updated, current_user)
    return with_google_calendar_url(updated)


@router.delete("/{appointment_id}", response_model=Message)
def delete_appointment(appointment_id: str, admin: AdminClient, current_user: CurrentUser):
    if uses_legacy_schema(current_user):
        delete_legacy_appointment(admin, current_user, appointment_id)
        return Message(message="Appointment deleted")
    repository = SupabaseRepository(admin, "appointments")
    appointment = repository.get(appointment_id)
    require_patient_access(admin, current_user, appointment["patient_id"], "appointment")
    repository.delete(appointment_id)
    return Message(message="Appointment deleted")
