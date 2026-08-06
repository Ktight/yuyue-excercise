"""Run the booking-to-feedback API smoke chain and save D-drive evidence."""

import json
from datetime import time, timedelta
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.attendance.models import Attendance
from apps.companies.models import Room, Store
from apps.courses.models import CourseBooking, CourseSchedule, CourseTemplate
from core.constants import AttendanceStatus


POSE_SEQUENCE = {
    'warmup': [{'name': '呼吸', 'duration': 5}],
    'main': [{'name': '战士二式', 'duration': 15}],
    'cooldown': [{'name': '休息术', 'duration': 5}],
}


class Command(BaseCommand):
    help = (
        'Execute the demo-account booking -> check-in -> confirm -> '
        'class record -> feedback smoke chain and write JSON evidence to D:.'
    )

    password = 'DemoPass123!'
    student_phone = '13910000004'
    trainer_phone = '13910000003'
    company_b_student_phone = '13910000006'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output-root',
            default='D:\\yuyue\\backups\\uat-evidence',
            help='Directory for smoke evidence JSON (must be on D:).',
        )
        parser.add_argument(
            '--skip-seed',
            action='store_true',
            help='Skip seed_demo_data before running the smoke chain.',
        )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('UAT smoke is restricted to DEBUG environments.')

        output_root = Path(options['output_root']).resolve()
        if not str(output_root).upper().startswith('D:\\'):
            raise CommandError('Evidence output must be located on D:.')

        if not options['skip_seed']:
            call_command('seed_demo_data', verbosity=0)

        student = User.objects.get(phone=self.student_phone)
        trainer = User.objects.get(phone=self.trainer_phone)
        schedule = self._pick_smoke_schedule(student, trainer)

        steps = []
        with override_settings(ATTENDANCE_CHECK_IN_EARLY_MINUTES=21 * 24 * 60):
            steps.extend(self._run_core_chain(student, trainer, schedule))
            steps.append(self._verify_class_record_filters(schedule, trainer))
            steps.append(self._verify_cross_tenant_denial(student))

        evidence = {
            'status': 'BACKEND_UAT_SMOKE_PASSED',
            'verified_at': timezone.now().isoformat(),
            'schedule_id': schedule.id,
            'student_phone': self.student_phone,
            'trainer_phone': self.trainer_phone,
            'steps': steps,
        }
        output_root.mkdir(parents=True, exist_ok=True)
        timestamp = timezone.localtime().strftime('%Y%m%d-%H%M%S')
        output_path = output_root / f'uat-smoke-{timestamp}.json'
        output_path.write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2),
            encoding='utf-8',
        )
        self.stdout.write(json.dumps(evidence, ensure_ascii=False, indent=2))
        self.stdout.write(self.style.SUCCESS(f'Evidence saved to {output_path}'))

    def _pick_smoke_schedule(self, student, trainer):
        today = timezone.localdate()
        for offset in range(7, 21):
            schedule = self._ensure_smoke_schedule(
                student,
                trainer,
                today + timedelta(days=offset),
            )
            if not CourseBooking.objects.filter(
                schedule=schedule,
                student=student,
                status='booked',
            ).exists():
                return schedule
        raise CommandError(
            'Unable to find an unused smoke schedule between day+7 and day+20.'
        )

    def _ensure_smoke_schedule(self, student, trainer, course_date):
        store = Store.objects.get(name='瑜悦演示门店', company=student.company)
        room = Room.objects.filter(store=store).order_by('id').first()
        if room is None:
            raise CommandError('Demo store room is missing; run seed_demo_data.')

        template = CourseTemplate.objects.filter(
            company=student.company,
            name='Demo Integration Group Course',
        ).first()
        if template is None:
            raise CommandError('Demo course template is missing; run seed_demo_data.')

        course_date = course_date
        schedule, _ = CourseSchedule.objects.update_or_create(
            company=student.company,
            store=store,
            room=room,
            course_template=template,
            trainer=trainer,
            course_date=course_date,
            start_time=time(0, 1),
            defaults={
                'end_time': time(23, 59),
                'capacity': 8,
                'schedule_mode': 'single',
                'status': 'published',
                'booking_deadline': timezone.now() + timedelta(days=1),
            },
        )
        schedule.end_time = time(23, 59)
        schedule.capacity = 8
        schedule.status = 'published'
        schedule.booking_deadline = timezone.now() + timedelta(days=1)
        schedule.save(
            update_fields=[
                'end_time',
                'capacity',
                'status',
                'booking_deadline',
                'updated_at',
            ]
        )
        return schedule

    def _login(self, phone):
        client = APIClient()
        response = client.post(
            '/api/auth/login/',
            {'phone': phone, 'password': self.password},
            format='json',
        )
        if response.status_code != 200:
            raise CommandError(f'Login failed for {phone}.')
        access_token = response.data['data']['access_token']
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        return client

    def _step(self, name, response, *, expected_status):
        if response.status_code != expected_status:
            raise CommandError(
                f'{name} failed: expected HTTP {expected_status}, '
                f'got {response.status_code}, body={response.data}'
            )
        return {
            'name': name,
            'status_code': response.status_code,
            'request_id': response.headers.get('X-Request-ID'),
            'code': response.data.get('code') if isinstance(response.data, dict) else None,
        }

    def _run_core_chain(self, student, trainer, schedule):
        client = self._login(self.student_phone)
        booking = client.post(
            '/api/bookings/',
            {'schedule_id': schedule.id},
            format='json',
        )
        booking_step = self._step('booking_create', booking, expected_status=201)
        booking_id = booking.data['data']['id']

        attendance = Attendance.objects.get(booking_id=booking_id)
        checked_in = client.post(
            f'/api/attendances/{attendance.id}/check-in/',
            {},
            format='json',
        )
        check_in_step = self._step('student_check_in', checked_in, expected_status=200)

        client = self._login(self.trainer_phone)
        confirmed = client.post(
            f'/api/attendances/{attendance.id}/confirm/',
            {'status': AttendanceStatus.PRESENT},
            format='json',
        )
        confirm_step = self._step('trainer_confirm', confirmed, expected_status=200)

        record = client.post(
            '/api/class-records/',
            {
                'attendance_id': attendance.id,
                'theme': 'UAT 冒烟核心链',
                'pose_sequence': POSE_SEQUENCE,
                'trainer_notes': '后端 UAT 冒烟',
                'homework': '继续呼吸练习',
                'completion_rating': 5,
            },
            format='json',
        )
        record_step = self._step('class_record_create', record, expected_status=201)
        record_id = record.data['data']['id']

        completed = client.post(
            f'/api/class-records/{record_id}/complete/',
            {},
            format='json',
        )
        complete_step = self._step(
            'class_record_complete',
            completed,
            expected_status=200,
        )

        client = self._login(self.student_phone)
        detail = client.get(f'/api/student/class-records/{record_id}/')
        detail_step = self._step('student_read_record', detail, expected_status=200)

        feedback = client.post(
            '/api/feedback/',
            {
                'class_record': record_id,
                'feeling': 'moderate',
                'improvement_note': '平衡感有进步',
                'comment': 'UAT 冒烟反馈',
            },
            format='json',
        )
        feedback_step = self._step('student_feedback', feedback, expected_status=201)

        duplicate = client.post(
            '/api/feedback/',
            {
                'class_record': record_id,
                'feeling': 'easy',
            },
            format='json',
        )
        duplicate_step = self._step(
            'feedback_duplicate_rejected',
            duplicate,
            expected_status=409,
        )
        duplicate_step['error_code'] = duplicate.data.get('code')

        return [
            booking_step,
            check_in_step,
            confirm_step,
            record_step,
            complete_step,
            detail_step,
            feedback_step,
            duplicate_step,
        ]

    def _verify_class_record_filters(self, schedule, trainer):
        client = self._login(self.trainer_phone)
        filtered = client.get(
            '/api/class-records/',
            {'schedule_id': schedule.id, 'status': 'completed'},
        )
        step = self._step(
            'class_record_filter_schedule_status',
            filtered,
            expected_status=200,
        )
        step['total'] = filtered.data['data']['total']
        return step

    def _verify_cross_tenant_denial(self, student):
        schedule_ids = list(
            CourseSchedule.objects.filter(
                company=student.company,
                status='published',
                course_date__gte=timezone.localdate(),
            ).values_list('id', flat=True)[:1]
        )
        if not schedule_ids:
            raise CommandError('No published schedule found for cross-tenant test.')
        client = self._login(self.company_b_student_phone)
        response = client.post(
            '/api/bookings/',
            {'schedule_id': schedule_ids[0]},
            format='json',
        )
        if response.status_code not in {403, 404}:
            raise CommandError(
                'Cross-tenant booking should return 403 or 404, '
                f'got {response.status_code}.'
            )
        return {
            'name': 'cross_tenant_booking_denied',
            'status_code': response.status_code,
            'request_id': response.headers.get('X-Request-ID'),
            'code': response.data.get('code') if isinstance(response.data, dict) else None,
            'actor_phone': self.company_b_student_phone,
        }
