import base64
import binascii
from datetime import datetime, timezone
import json
from urllib.parse import urlencode

from django.conf import settings
from django.core import signing
from django.utils import timezone as django_timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from interfaces.api.schema import authorization_contract, error_responses, id_parameter, pagination_parameters

from application.commands.scheduling import cancel_course, create_course, update_course
from application.errors import ValidationError
from application.queries.scheduling import (
    get_course,
    get_venue_availability,
    list_courses,
    list_venue_courses,
)
from interfaces.api.auth.views import ApplicationAPIView

from .serializers import (
    AvailabilityQuerySerializer,
    CourseCancellationSerializer,
    CourseCreateSerializer,
    CoursePatchSerializer,
    serialize_availability,
    serialize_course,
    CourseEnvelopeSerializer, CourseListEnvelopeSerializer, AvailabilityEnvelopeSerializer,
)


_CURSOR_SIGNER = signing.Signer(
    key=settings.SECRET_KEY,
    salt="interfaces.api.scheduling.course-cursor.v1",
)

_COURSE_READ = authorization_contract(
    roles=("owner", "coach", "member"),
    scope="owner_all;coach_assigned_courses;member_own_courses",
)
_COURSE_DETAIL = authorization_contract(
    roles=("owner", "coach", "member"),
    scope="owner_all;coach_assigned_courses;member_own_courses",
    hides_parent=True,
)
_COURSE_OWNER_WRITE = authorization_contract(
    roles=("owner", "coach", "member"),
    scope="owner_all;coach_assigned_courses;member_own_courses",
    hides_parent=True, action="owner_only", state_conflicts=True,
)
_COURSE_CREATE = authorization_contract(
    roles=("owner",), scope="owner_global", action="owner_only", state_conflicts=True,
)
_VENUE_OWNER_READ = authorization_contract(
    roles=("owner",), scope="owner_only", hides_parent=True, action="owner_only",
    action_before_parent=True,
)


def _invalid(field: str, code: str, message: str) -> ValidationError:
    return ValidationError(code="invalid_request", details={"fields": {field: [{"code": code, "message": message}]}})


def _utc_z(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _encode_cursor(course) -> str:
    raw = json.dumps({"id": course.id, "starts_at": _utc_z(course.starts_at)},
                     ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")
    payload = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return _CURSOR_SIGNER.sign(payload)


def _decode_cursor(token: str) -> tuple[datetime, int]:
    try:
        payload = _CURSOR_SIGNER.unsign(token)
        padded = payload + "=" * (-len(payload) % 4)
        raw = base64.b64decode(padded.encode("ascii"), altchars=b"-_", validate=True)
        data = json.loads(raw.decode("ascii"))
        item_id = data["id"]
        starts = datetime.fromisoformat(data["starts_at"].replace("Z", "+00:00"))
    except (signing.BadSignature, binascii.Error, UnicodeError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        raise _invalid("cursor", "invalid_cursor", "游标无效。") from None
    if (not isinstance(data, dict) or set(data) != {"id", "starts_at"} or type(item_id) is not int
            or item_id < 1 or starts.tzinfo is None):
        raise _invalid("cursor", "invalid_cursor", "游标无效。")
    class Position:
        id = item_id
        starts_at = starts
    if _encode_cursor(Position) != token:
        raise _invalid("cursor", "invalid_cursor", "游标无效。")
    return starts, item_id


def _query_once(request, allowed: set[str]) -> None:
    unknown = set(request.query_params) - allowed
    if unknown:
        raise ValidationError(code="invalid_request", details={"fields": {
            field: [{"code": "unknown_field", "message": "未知参数。"}] for field in sorted(unknown)}})
    for field in allowed:
        if len(request.query_params.getlist(field)) > 1:
            raise _invalid(field, "multiple_values", "参数只能提供一次。")


def _reject_query(request) -> None:
    _query_once(request, set())


def _pagination(request):
    _query_once(request, {"page_size", "cursor"})
    raw = request.query_params.get("page_size", "50")
    if not raw.isascii() or not raw.isdecimal() or str(int(raw)) != raw:
        raise _invalid("page_size", "invalid_integer", "分页大小必须是 canonical 整数。")
    page_size = int(raw)
    if not 1 <= page_size <= 100:
        raise _invalid("page_size", "out_of_range", "分页大小必须在 1 到 100 之间。")
    token = request.query_params.get("cursor")
    return page_size, _decode_cursor(token) if token is not None else None


def _course_list_response(request, courses):
    page_size, position = _pagination(request)
    remaining = tuple(course for course in courses if position is None or (course.starts_at, course.id) < position)
    page = remaining[:page_size]
    next_link = None
    if len(remaining) > page_size:
        next_link = f"{request.path}?{urlencode({'page_size': page_size, 'cursor': _encode_cursor(page[-1])})}"
    return Response({"data": [serialize_course(course) for course in page],
                     "meta": {"page_size": page_size}, "links": {"next": next_link}})


class SchedulingAPIView(ApplicationAPIView):
    permission_classes = [IsAuthenticated]


class CourseListView(SchedulingAPIView):
    @extend_schema(operation_id="courses_list", parameters=pagination_parameters(default_page_size=50), responses={200: CourseListEnvelopeSerializer, **error_responses(400, 401, 500)}, extensions=_COURSE_READ)
    def get(self, request):
        now = django_timezone.now()
        courses = list_courses(actor_account_id=request.user.id, now=now)
        return _course_list_response(request, courses)

    @extend_schema(operation_id="courses_create", request=CourseCreateSerializer, responses={201: CourseEnvelopeSerializer, **error_responses(400, 401, 403, 409, 415, 500)}, extensions=_COURSE_CREATE)
    def post(self, request):
        _reject_query(request)
        data = self.validate(CourseCreateSerializer(data=request.data))
        course = create_course(actor_account_id=request.user.id, **data)
        view = get_course(actor_account_id=request.user.id, course_id=course.id, now=django_timezone.now())
        return Response({"data": serialize_course(view)}, status=status.HTTP_201_CREATED)


class CourseDetailView(SchedulingAPIView):
    @extend_schema(operation_id="courses_retrieve", parameters=[id_parameter("course_id")], responses={200: CourseEnvelopeSerializer, **error_responses(400, 401, 404, 500)}, extensions=_COURSE_DETAIL)
    def get(self, request, course_id: int):
        course_id = int(course_id)
        course = get_course(actor_account_id=request.user.id, course_id=course_id, now=django_timezone.now())
        _reject_query(request)
        return Response({"data": serialize_course(course)})

    @extend_schema(operation_id="courses_update", parameters=[id_parameter("course_id")], request=CoursePatchSerializer, responses={200: CourseEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)}, extensions=_COURSE_OWNER_WRITE)
    def patch(self, request, course_id: int):
        course_id = int(course_id)
        get_course(actor_account_id=request.user.id, course_id=course_id, now=django_timezone.now())
        _reject_query(request)
        data = self.validate(CoursePatchSerializer(data=request.data))
        update_course(actor_account_id=request.user.id, course_id=course_id, **data)
        course = get_course(actor_account_id=request.user.id, course_id=course_id, now=django_timezone.now())
        return Response({"data": serialize_course(course)})


class CourseCancellationView(SchedulingAPIView):
    @extend_schema(operation_id="course_cancellation_create", parameters=[id_parameter("course_id")], request=CourseCancellationSerializer, responses={200: CourseEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)}, extensions=_COURSE_OWNER_WRITE)
    def post(self, request, course_id: int):
        course_id = int(course_id)
        get_course(actor_account_id=request.user.id, course_id=course_id, now=django_timezone.now())
        _reject_query(request)
        data = self.validate(CourseCancellationSerializer(data=request.data))
        cancel_course(actor_account_id=request.user.id, course_id=course_id, **data)
        course = get_course(actor_account_id=request.user.id, course_id=course_id, now=django_timezone.now())
        return Response({"data": serialize_course(course)})


class VenueAvailabilityView(SchedulingAPIView):
    @extend_schema(operation_id="venue_availability_retrieve", parameters=[id_parameter("venue_id"), AvailabilityQuerySerializer], responses={200: AvailabilityEnvelopeSerializer, **error_responses(400, 401, 403, 404, 500)}, extensions=_VENUE_OWNER_READ)
    def get(self, request, venue_id: int):
        venue_id = int(venue_id)
        _query_once(request, {"start_at", "end_at"})
        data = self.validate(AvailabilityQuerySerializer(data=request.query_params))
        result = get_venue_availability(actor_account_id=request.user.id, venue_id=venue_id,
                                        starts_at=data["start_at"], ends_at=data["end_at"])
        return Response({"data": serialize_availability(result)})


class VenueCourseListView(SchedulingAPIView):
    @extend_schema(operation_id="venue_courses_list", parameters=[id_parameter("venue_id"), *pagination_parameters(default_page_size=50)], responses={200: CourseListEnvelopeSerializer, **error_responses(400, 401, 403, 404, 500)}, extensions=_VENUE_OWNER_READ)
    def get(self, request, venue_id: int):
        venue_id = int(venue_id)
        now = django_timezone.now()
        courses = list_venue_courses(actor_account_id=request.user.id, venue_id=venue_id, now=now)
        return _course_list_response(request, courses)
