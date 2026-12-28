from django.shortcuts import redirect, get_object_or_404
from django.http import HttpRequest, JsonResponse, FileResponse
from django.views.generic import TemplateView, View, ListView
from django.db.models import Count
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from WorldIT.decorators import required_type
from django.urls import reverse
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.utils import timezone


from ..models import Quiz, QuizSession, Question
from ..forms import QuizBasicForm, QuestionForm
from ..services import get_or_create_room, make_qr_image, get_question_stats, get_finish_stats, get_student_result, get_questions_list, build_finish_excel, get_room_page, get_room_state
from ..services import get_answers_from_post, validate_answers, save_answers, get_answers_for_form, MAX_ANSWERS

mentor_only = [
    login_required,
    required_type(["mentor", "admin"]),
]


@method_decorator(mentor_only, name="dispatch")
class QuizListView(ListView):
    template_name = "quizzes/mentor/list/quizzes.html"
    context_object_name = "quizzes"
    per_page_options = [6, 9, 12, 24]

    def get_paginate_by(self, queryset):
        try:
            per_page = int(self.request.GET.get("per_page", 6))
        except ValueError:
            per_page = 6

        if per_page not in self.per_page_options:
            per_page = 6

        return per_page

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(queryset, page_size, allow_empty_first_page = True)

        try:
            page_number = int(self.request.GET.get(self.page_kwarg, 1))
        except ValueError:
            page_number = 1

        page_number = min(max(page_number, 1), paginator.num_pages)
        page = paginator.page(page_number)

        return paginator, page, page.object_list, page.has_other_pages()

    def get_queryset(self):
        return (
            Quiz.objects.all()
            .select_related("preview_question")
            .prefetch_related("preview_question__answers")
            .annotate(
                questions_total = Count("questions", distinct = True),
                attempts_total = Count("sessions__attempts", distinct = True),
            )
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        all_quizzes = Quiz.objects.all()
        page_obj = context["page_obj"]

        context["per_page"] = self.get_paginate_by(None)
        context["per_page_options"] = self.per_page_options
        context["total_count"] = all_quizzes.count()
        context["published_count"] = all_quizzes.filter(status = Quiz.STATUS_PUBLISHED).count()
        context["draft_count"] = all_quizzes.filter(status = Quiz.STATUS_DRAFT).count()
        context["first_number"] = page_obj.start_index()
        return context


@method_decorator(mentor_only, name="dispatch")
class QuizCreateView(TemplateView):
    template_name = "quizzes/mentor/create/basic.html"

    def get_quiz(self, request, quiz_id):
        if quiz_id is None:
            return None

        quiz = get_object_or_404(Quiz, id = quiz_id)
        is_admin = "admin" in request.user.account_types

        if quiz.author != request.user and not is_admin:
            return None

        return quiz

    def get_card_number(self, quiz):
        if quiz is None:
            return 1

        return Quiz.objects.filter(created_at__gt = quiz.created_at).count() + 1

    def get(self, request: HttpRequest, quiz_id = None, *args, **kwargs):
        quiz = self.get_quiz(request, quiz_id)

        if quiz_id is not None and quiz is None:
            return redirect("mentor_quiz_list")

        form = QuizBasicForm(instance = quiz)
        card_number = self.get_card_number(quiz)

        return self.render_to_response(self.get_context_data(form = form, quiz = quiz, card_number = card_number))

    def post(self, request: HttpRequest, quiz_id = None, *args, **kwargs):
        quiz = self.get_quiz(request, quiz_id)

        if quiz_id is not None and quiz is None:
            return redirect("mentor_quiz_list")

        form = QuizBasicForm(request.POST, request.FILES, instance = quiz)

        if not form.is_valid():
            card_number = self.get_card_number(quiz)
            return self.render_to_response(self.get_context_data(form = form, quiz = quiz, card_number = card_number))

        quiz = form.save(commit = False)

        if quiz.author_id is None:
            quiz.author = request.user

        quiz.save()

        if request.POST.get("action") == "next":
            return redirect("mentor_quiz_questions", quiz_id = quiz.id)

        return redirect("mentor_quiz_edit", quiz_id = quiz.id)


@method_decorator(mentor_only, name="dispatch")
class QuestionEditView(TemplateView):
    template_name = "quizzes/mentor/create/questions.html"

    def get_quiz(self, request, quiz_id):
        quiz = get_object_or_404(Quiz, id = quiz_id)
        is_admin = "admin" in request.user.account_types

        if quiz.author != request.user and not is_admin:
            return None

        return quiz

    def get_question(self, quiz, question_id):
        if question_id is None:
            return None

        return get_object_or_404(Question, id = question_id, quiz = quiz)

    def get_page_context(self, quiz, question, form, answers):
        questions = list(quiz.questions.all())

        next_question = None

        if question is None:
            number = len(questions) + 1
            previous_question = questions[-1] if questions else None
        else:
            index = questions.index(question)
            number = index + 1
            previous_question = questions[index - 1] if index > 0 else None

            if index + 1 < len(questions):
                next_question = questions[index + 1]

        return self.get_context_data(
            quiz = quiz,
            question = question,
            form = form,
            answers = answers["answers"],
            correct_text = answers["correct_text"],
            alternatives = answers["alternatives"],
            number = number,
            previous_question = previous_question,
            next_question = next_question,
            max_answers = MAX_ANSWERS,
        )

    def get(self, request: HttpRequest, quiz_id: int, question_id = None, *args, **kwargs):
        quiz = self.get_quiz(request, quiz_id)

        if quiz is None:
            return redirect("mentor_quiz_list")

        question = self.get_question(quiz, question_id)
        form = QuestionForm(instance = question)
        answers = get_answers_for_form(question)

        return self.render_to_response(self.get_page_context(quiz, question, form, answers))

    def post(self, request: HttpRequest, quiz_id: int, question_id = None, *args, **kwargs):
        quiz = self.get_quiz(request, quiz_id)

        if quiz is None:
            return JsonResponse({"success": False, "errors": {"form": "Немає доступу"}}, status = 403)

        question = self.get_question(quiz, question_id)
        action = request.POST.get("action")

        form = QuestionForm(request.POST, request.FILES, instance = question)
        question_type = request.POST.get("type", Question.TYPE_ONE)
        answers_data = get_answers_from_post(request.POST, question_type)

        is_empty_new = question is None and not request.POST.get("text", "").strip()

        if action == "create" and is_empty_new:
            return JsonResponse({"success": True, "url": reverse("mentor_quiz_questions", args = [quiz.id])})

        if action == "finish" and is_empty_new:
            if not quiz.questions.exists():
                return JsonResponse({"success": False, "errors": {"form": "Додайте хоча б одне запитання"}}, status = 400)

            quiz.status = Quiz.STATUS_PUBLISHED
            quiz.save()

            return JsonResponse({"success": True, "url": reverse("mentor_quiz_list")})

        errors = {}

        if not form.is_valid():
            for field_name, field_errors in form.errors.items():
                errors[field_name] = field_errors[0]

        answers_error = validate_answers(answers_data, question_type)

        if answers_error:
            errors["answers"] = answers_error

        if errors:
            return JsonResponse({"success": False, "errors": errors}, status = 400)

        question = form.save(commit = False)

        if question.quiz_id is None:
            question.quiz = quiz
            question.order_number = quiz.questions.count() + 1

        question.save()
        save_answers(question, answers_data)

        # if action == "next":
        #     return JsonResponse({"success": True, "url": reverse("mentor_quiz_questions", args = [quiz.id])})
        if action == "create":
            return JsonResponse({"success": True, "url": reverse("mentor_quiz_questions", args = [quiz.id])})

        if action == "finish":
            quiz.status = Quiz.STATUS_PUBLISHED
            quiz.save()
            return JsonResponse({"success": True, "url": reverse("mentor_quiz_list")})

        questions = list(quiz.questions.all())

        return JsonResponse({
            "success": True,
            "question_id": question.id,
            "number": questions.index(question) + 1,
            "edit_url": reverse("mentor_question_edit", args = [quiz.id, question.id]),
            "status": quiz.get_status_display(),
        })


@method_decorator(mentor_only, name="dispatch")
class QuizDeleteView(View):
    def post(self, request: HttpRequest, quiz_id: int):
        quiz = get_object_or_404(Quiz, id = quiz_id)
        is_admin = "admin" in request.user.account_types

        if quiz.author != request.user and not is_admin:
            return redirect("mentor_quiz_list")

        quiz.delete()

        return redirect("mentor_quiz_list")


@method_decorator(mentor_only, name="dispatch")
class StartRoomView(View):
    def get(self, request: HttpRequest, quiz_id: int):
        quiz = get_object_or_404(Quiz, id=quiz_id)
        mentor = getattr(request.user, "profile_mentor", None)

        room = get_or_create_room(quiz, mentor)

        return redirect("mentor_lobby", room_id=room.id)


@method_decorator(mentor_only, name="dispatch")
class QuizLobbyView(TemplateView):
    template_name = "quizzes/mentor/lobby.html"
    room_status = QuizSession.STATUS_LOBBY

    def get(self, request: HttpRequest, room_id: int, *args, **kwargs):
        self.room = get_object_or_404(QuizSession, id=room_id)

        mentor = getattr(request.user, "profile_mentor", None)
        is_admin = "admin" in request.user.account_types

        if self.room.mentor != mentor and not is_admin:
            return redirect("debug_main")

        # Кімната вже в іншому стані — ведемо ментора на потрібну сторінку
        if self.room.status != self.room_status:
            return redirect(get_room_page(self.room, "mentor"), room_id = room_id)

        return super().get(request, room_id=room_id, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["room"] = self.room

        if self.room.code:
            invite_url = self.request.build_absolute_uri(
                reverse("student_join", args=[self.room.code])
            )
            
            context["invite_url"] = invite_url
            context["qr_image"] = make_qr_image(invite_url)

        return context

@method_decorator(mentor_only, name="dispatch")
class StartQuizView(View):
    def post(self, request: HttpRequest, room_id: int):
        room = get_object_or_404(QuizSession, id=room_id)

        mentor = getattr(request.user, "profile_mentor", None)
        is_admin = "admin" in request.user.account_types

        if room.mentor != mentor and not is_admin:
            return JsonResponse({"success": False, "message": "Це не ваша кімната"}, status = 403)

        question_url = reverse("mentor_question", args=[room.id])

        # Вікторину вже запущено (наприклад, подвійне натискання) — просто ведемо на питання
        if room.status == QuizSession.STATUS_STARTED:
            return JsonResponse({"success": True, "url": question_url})

        if room.status == QuizSession.STATUS_FINISHED:
            return JsonResponse({"success": False, "message": "Вікторину вже завершено"}, status = 400)

        if not room.active_attempts.exists():
            return JsonResponse({"success": False, "message": "У кімнаті ще немає учасників"}, status = 400)

        room.status = QuizSession.STATUS_STARTED
        room.started_at = timezone.now()

        room.question_started_at = timezone.now()
        room.question_opened_at = room.question_started_at
        room.save()

        channel_layer = get_channel_layer()
        student_url = reverse("student_question", args=[room.id])

        async_to_sync(channel_layer.group_send)(
            f"room_{room.id}",
            {
                "type": "quiz_started",
                "url": student_url,
            }
        )

        return JsonResponse({"success": True, "url": question_url})

class MentorQuestionView(QuizLobbyView):
    template_name = "quizzes/mentor/question.html"
    room_status = QuizSession.STATUS_STARTED

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        question = self.room.current_question

        answers = []
        if question:
            answers = question.answers.all()

        context["question"] = question
        context["answers"] = answers

        return context


class MentorFinishView(QuizLobbyView):
    template_name = "quizzes/mentor/finish.html"
    room_status = QuizSession.STATUS_FINISHED


@method_decorator(mentor_only, name="dispatch")
class MentorRoomStateView(View):
    def get(self, request: HttpRequest, room_id: int):
        room = get_object_or_404(QuizSession, id = room_id)

        mentor = getattr(request.user, "profile_mentor", None)
        is_admin = "admin" in request.user.account_types

        if room.mentor != mentor and not is_admin:
            return JsonResponse({"error": "Немає доступу"}, status = 403)

        return JsonResponse(get_room_state(room, "mentor"))


@method_decorator(mentor_only, name="dispatch")
class QuestionStatsView(View):
    def get(self, request: HttpRequest, room_id: int):
        room = get_object_or_404(QuizSession, id = room_id)

        mentor = getattr(request.user, "profile_mentor", None)
        is_admin = "admin" in request.user.account_types

        if room.mentor != mentor and not is_admin:
            return JsonResponse({"error": "Немає доступу"}, status = 403)

        if room.current_question is None:
            return JsonResponse({"error": "Питання не знайдено"}, status = 404)

        return JsonResponse(get_question_stats(room))

@method_decorator(mentor_only, name="dispatch")
class FinishStatsView(View):
    def get(self, request: HttpRequest, room_id: int):
        room = get_object_or_404(QuizSession, id = room_id)

        mentor = getattr(request.user, "profile_mentor", None)
        is_admin = "admin" in request.user.account_types

        if room.mentor != mentor and not is_admin:
            return JsonResponse({"error": "Немає доступу"}, status = 403)

        return JsonResponse(get_finish_stats(room))

@method_decorator(mentor_only, name="dispatch")
class StudentResultView(View):
    def get(self, request: HttpRequest, room_id: int, student_id: int):
        room = get_object_or_404(QuizSession, id = room_id)
        mentor = getattr(request.user, "profile_mentor", None)
        is_admin = "admin" in request.user.account_types

        if room.mentor != mentor and not is_admin:
            return JsonResponse({"error": "Немає доступу"}, status = 403)

        result = get_student_result(room, student_id)

        if result is None:
            return JsonResponse({"error": "Учня не знайдено"}, status = 404)

        return JsonResponse(result)

@method_decorator(mentor_only, name="dispatch")
class QuestionsListView(View):
    def get(self, request: HttpRequest, room_id: int):
        room = get_object_or_404(QuizSession, id = room_id)
        mentor = getattr(request.user, "profile_mentor", None)
        is_admin = "admin" in request.user.account_types

        if room.mentor != mentor and not is_admin:
            return JsonResponse({"error": "Немає доступу"}, status = 403)

        return JsonResponse(get_questions_list(room))

@method_decorator(mentor_only, name="dispatch")
class ExportExcelView(View):
    def get(self, request: HttpRequest, room_id: int):
        room = get_object_or_404(QuizSession, id = room_id)
        mentor = getattr(request.user, "profile_mentor", None)
        is_admin = "admin" in request.user.account_types

        if room.mentor != mentor and not is_admin:
            return JsonResponse({"error": "Немає доступу"}, status = 403)

        excel_file = build_finish_excel(room)

        return FileResponse(excel_file, as_attachment = True, filename = f"{room.quiz.title}.xlsx")