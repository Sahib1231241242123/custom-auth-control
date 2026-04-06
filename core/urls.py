from django.urls import path

from core import views

urlpatterns = [
    path("auth/register/", views.RegisterAPIView.as_view(), name="register"),
    path("auth/login/", views.LoginAPIView.as_view(), name="login"),
    path("auth/logout/", views.LogoutAPIView.as_view(), name="logout"),
    path("auth/profile/", views.ProfileAPIView.as_view(), name="profile"),
    path("access/meta/", views.AccessMetaAPIView.as_view(), name="access-meta"),
    path("access/rules/", views.AccessRuleListCreateAPIView.as_view(), name="access-rules"),
    path(
        "access/rules/<int:pk>/",
        views.AccessRuleDetailAPIView.as_view(),
        name="access-rule-detail",
    ),
    path(
        "access/user-roles/",
        views.UserRoleListCreateAPIView.as_view(),
        name="user-roles",
    ),
    path(
        "access/user-roles/<int:pk>/",
        views.UserRoleDetailAPIView.as_view(),
        name="user-role-detail",
    ),
    path("mock/projects/", views.MockProjectsAPIView.as_view(), name="mock-projects"),
    path("mock/reports/", views.MockReportsAPIView.as_view(), name="mock-reports"),
]
