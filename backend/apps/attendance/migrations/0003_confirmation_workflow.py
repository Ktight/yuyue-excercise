from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def migrate_existing_attendance(apps, schema_editor):
    Attendance = apps.get_model('attendance', 'Attendance')
    CourseBooking = apps.get_model('courses', 'CourseBooking')
    for attendance in Attendance.objects.all().iterator():
        update_fields = []
        if attendance.status == 'absent' and attendance.checked_by_id is None:
            attendance.status = 'pending'
            update_fields.append('status')
        elif attendance.status in {'present', 'late', 'leave', 'absent'}:
            attendance.confirmed_at = attendance.updated_at
            attendance.confirmed_by_id = attendance.checked_by_id
            update_fields.extend(['confirmed_at', 'confirmed_by'])
        if update_fields:
            attendance.save(update_fields=update_fields)

    for booking in CourseBooking.objects.filter(status='booked').iterator():
        Attendance.objects.get_or_create(
            booking_id=booking.id,
            defaults={
                'company_id': booking.company_id,
                'schedule_id': booking.schedule_id,
                'student_id': booking.student_id,
                'status': 'pending',
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ('attendance', '0002_phase13_performance_indexes'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name='attendance',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', '待签到'),
                    ('checked_in', '待教练确认'),
                    ('present', '已到'),
                    ('late', '迟到'),
                    ('absent', '缺席'),
                    ('leave', '请假'),
                ],
                default='pending',
                max_length=12,
            ),
        ),
        migrations.AddField(
            model_name='attendance',
            name='confirmation_note',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name='attendance',
            name='confirmed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='attendance',
            name='confirmed_by',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='confirmed_attendances',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(
            migrate_existing_attendance,
            migrations.RunPython.noop,
        ),
    ]
