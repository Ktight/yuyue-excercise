from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.attendance.models import Attendance
from apps.companies.models import Company, Room, Store
from apps.courses.models import CourseBooking, CourseSchedule
from apps.members.models import StudentProfile
from apps.members.services import get_membership_status
from core.constants import AttendanceStatus, MembershipStatus, UserRole


class DemoDataCommandTests(TestCase):
    @override_settings(DEBUG=False)
    def test_command_is_blocked_outside_debug_environments(self):
        with self.assertRaises(CommandError):
            call_command('seed_demo_data', verbosity=0)

    @override_settings(DEBUG=True)
    def test_command_creates_repeatable_phase_1_7_integration_data(self):
        call_command('seed_demo_data', verbosity=0)
        call_command('seed_demo_data', verbosity=0)

        self.assertGreaterEqual(Company.objects.count(), 2)
        self.assertGreaterEqual(Store.objects.count(), 2)
        company_a = Company.objects.get(name='瑜悦演示公司')
        company_b = Company.objects.get(name='Demo Company B')
        self.assertEqual(Store.objects.filter(company=company_a).count(), 2)
        self.assertEqual(Store.objects.filter(company=company_b).count(), 1)
        self.assertEqual(
            set(User.objects.values_list('role', flat=True)),
            {
                UserRole.SUPER_ADMIN,
                UserRole.COMPANY_ADMIN,
                UserRole.STORE_MANAGER,
                UserRole.TRAINER,
                UserRole.STUDENT,
            },
        )

        role_accounts = {
            UserRole.SUPER_ADMIN: '13910000000',
            UserRole.COMPANY_ADMIN: '13910000001',
            UserRole.STORE_MANAGER: '13910000002',
            UserRole.TRAINER: '13910000003',
            UserRole.STUDENT: '13910000004',
        }
        for role, phone in role_accounts.items():
            client = APIClient()
            response = client.post(
                '/api/auth/login/',
                {'phone': phone, 'password': 'DemoPass123!'},
                format='json',
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data['data']['user']['role'], role)

        company_admin_client = APIClient()
        company_admin_client.force_authenticate(
            User.objects.get(phone='13910000001')
        )
        stores_response = company_admin_client.get('/api/stores/')
        self.assertEqual(stores_response.status_code, 200)
        visible_store_ids = {
            item['id'] for item in stores_response.data['data']['items']
        }
        self.assertEqual(
            visible_store_ids,
            set(
                Store.objects.filter(company=company_a)
                .values_list('id', flat=True)
            ),
        )
        profiles = StudentProfile.objects.select_related('user').all()
        membership_statuses = {
            get_membership_status(profile)[0] for profile in profiles
        }
        self.assertTrue(
            {
                MembershipStatus.ACTIVE,
                MembershipStatus.EXPIRED,
                MembershipStatus.EXHAUSTED,
            }.issubset(membership_statuses)
        )

        room = Room.objects.get(name='Demo Integration Room')
        schedules = CourseSchedule.objects.filter(room=room)
        self.assertEqual(schedules.count(), 9)
        self.assertTrue(
            {'published', 'cancelled', 'completed'}.issubset(
                set(schedules.values_list('status', flat=True))
            )
        )
        self.assertTrue(
            {'booked', 'cancelled'}.issubset(
                set(
                    CourseBooking.objects.filter(schedule__room=room)
                    .values_list('status', flat=True)
                )
            )
        )
        self.assertEqual(
            set(
                Attendance.objects.filter(schedule__room=room)
                .values_list('status', flat=True)
            ),
            {
                AttendanceStatus.ABSENT,
                AttendanceStatus.PRESENT,
                AttendanceStatus.LATE,
                AttendanceStatus.LEAVE,
            },
        )
