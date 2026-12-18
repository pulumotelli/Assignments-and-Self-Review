"""Automated tests for the polls application."""

import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Choice, Question


def create_question(question_text: str, days: int) -> Question:
    """Create a Question published the given offset of ``days`` from now."""
    pub_time = timezone.now() + datetime.timedelta(days=days)
    return Question.objects.create(
        question_text=question_text,
        pub_date=pub_time,
    )


class QuestionModelTests(TestCase):
    """Tests for Question model methods."""

    def test_was_published_recently_with_future_question(self) -> None:
        """was_published_recently() returns False for future pub_date."""
        future_time = timezone.now() + datetime.timedelta(days=30)
        future_question = Question(pub_date=future_time)
        self.assertIs(future_question.was_published_recently(), False)

    def test_was_published_recently_with_old_question(self) -> None:
        """was_published_recently() returns False if older than 1 day."""
        old_time = timezone.now() - datetime.timedelta(days=1, seconds=1)
        old_question = Question(pub_date=old_time)
        self.assertIs(old_question.was_published_recently(), False)

    def test_was_published_recently_with_recent_question(self) -> None:
        """was_published_recently() returns True if within the last day."""
        recent_time = timezone.now() - datetime.timedelta(
            hours=23,
            minutes=59,
            seconds=59,
        )
        recent_question = Question(pub_date=recent_time)
        self.assertIs(recent_question.was_published_recently(), True)


class QuestionIndexViewTests(TestCase):
    """Tests for the polls index view."""

    def test_no_questions(self) -> None:
        """If no questions exist, an appropriate message is displayed."""
        response = self.client.get(reverse("polls:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No polls are available.")
        self.assertQuerySetEqual(response.context["latest_question_list"], [])

    def test_past_question(self) -> None:
        """Questions with a pub_date in the past appear on the index page."""
        question = create_question(question_text="Past question.", days=-30)
        response = self.client.get(reverse("polls:index"))
        self.assertQuerySetEqual(
            response.context["latest_question_list"],
            [question],
        )

    def test_future_question(self) -> None:
        """Questions with a future pub_date are excluded from index."""
        create_question(question_text="Future question.", days=30)
        response = self.client.get(reverse("polls:index"))
        self.assertContains(response, "No polls are available.")
        self.assertQuerySetEqual(response.context["latest_question_list"], [])

    def test_future_question_and_past_question(self) -> None:
        """Only past questions display when both past and future exist."""
        question = create_question(question_text="Past question.", days=-30)
        create_question(question_text="Future question.", days=30)
        response = self.client.get(reverse("polls:index"))
        self.assertQuerySetEqual(
            response.context["latest_question_list"],
            [question],
        )

    def test_two_past_questions(self) -> None:
        """Multiple past questions are ordered newest first."""
        question1 = create_question(
            question_text="Past question 1.",
            days=-30,
        )
        question2 = create_question(
            question_text="Past question 2.",
            days=-5,
        )
        response = self.client.get(reverse("polls:index"))
        self.assertQuerySetEqual(
            response.context["latest_question_list"],
            [question2, question1],
        )


class QuestionDetailViewTests(TestCase):
    """Tests for the polls detail view."""

    def test_future_question(self) -> None:
        """Detail view for a future question returns HTTP 404."""
        future_question = create_question(
            question_text="Future question.",
            days=5,
        )
        url = reverse("polls:detail", args=(future_question.id,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_past_question(self) -> None:
        """Detail view for a past question displays its question text."""
        past_question = create_question(
            question_text="Past Question.",
            days=-5,
        )
        url = reverse("polls:detail", args=(past_question.id,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, past_question.question_text)


class QuestionResultsAndVoteTests(TestCase):
    """Tests for voting and results views."""

    def test_results_future_question_returns_404(self) -> None:
        """Results view for a future question returns HTTP 404."""
        future_question = create_question(
            question_text="Future results question.",
            days=5,
        )
        url = reverse("polls:results", args=(future_question.id,))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_vote_without_choice_displays_error(self) -> None:
        """Posting without a choice re-renders detail with an error message."""
        question = create_question(question_text="Favorite color?", days=-1)
        Choice.objects.create(question=question, choice_text="Blue")
        response = self.client.post(
            reverse("polls:vote", args=(question.id,)),
            data={},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You didn&#x27;t select a choice.")

    def test_vote_valid_choice_increments_and_redirects(self) -> None:
        """Posting a valid choice increments votes and redirects to results."""
        question = create_question(question_text="Favorite editor?", days=-1)
        choice = Choice.objects.create(
            question=question,
            choice_text="VS Code",
        )
        response = self.client.post(
            reverse("polls:vote", args=(question.id,)),
            data={"choice": choice.id},
        )
        self.assertRedirects(
            response,
            reverse("polls:results", args=(question.id,)),
        )
        choice.refresh_from_db()
        self.assertEqual(choice.votes, 1)


class PollsStaticAndAdminTests(TestCase):
    """Tests for static stylesheet rendering and custom admin branding."""

    def test_index_loads_static_stylesheet(self) -> None:
        """Index page includes the polls stylesheet link."""
        response = self.client.get(reverse("polls:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "polls/style.css")

    def test_admin_login_uses_custom_base_site(self) -> None:
        """Admin interface renders the custom Polls Administration header."""
        response = self.client.get(reverse("admin:login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Polls Administration")
