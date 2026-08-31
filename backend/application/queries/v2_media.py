"""Private-media lookup queries."""

from django.db.models import Q

from apps.training.models import ClassMedia, MediaReference


def available_media_for_storage_key(storage_key: str | None):
    reference = MediaReference.objects.filter(
        state=MediaReference.State.AVAILABLE,
    ).filter(
        Q(storage_key=storage_key) | Q(thumbnail_storage_key=storage_key),
    ).first()
    class_media = None
    if reference is None:
        class_media = ClassMedia.objects.filter(
            storage_state=ClassMedia.StorageState.AVAILABLE,
        ).filter(
            Q(storage_key=storage_key) | Q(thumbnail_storage_key=storage_key),
        ).first()
    return reference, class_media
