from django.urls import path

from . import views

app_name = "attempts"

urlpatterns = [
    path("", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("quiz/<int:test_id>/", views.quiz_view, name="quiz"),
    path("quiz/<int:test_id>/status/", views.test_status_view, name="test_status"),
    path("quiz/<int:test_id>/answer/", views.submit_answer_view, name="submit_answer"),
    path("quiz/<int:test_id>/submit/", views.submit_test_view, name="submit_test"),
    path("quiz/<int:test_id>/finish/", views.finish_test_view, name="finish_test"),
    path("quiz/<int:test_id>/result/", views.test_result_view, name="test_result"),
]
