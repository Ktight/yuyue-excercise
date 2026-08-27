from django.urls import path

from .views import AccountCollectionView, AccountDetailView, AccountRoleView


app_name = "accounts"

urlpatterns = [
    path("", AccountCollectionView.as_view(), name="collection"),
    path("<int:account_id>", AccountDetailView.as_view(), name="detail"),
    path(
        "<int:account_id>/roles/<str:role>",
        AccountRoleView.as_view(),
        name="role",
    ),
]
