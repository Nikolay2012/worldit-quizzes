import random
from django.db import IntegrityError
from django.urls import reverse

from ..models import QuizSession, QuizAttempt, AttemptAnswer


def generate_code():
    while True:
        str_code = ''
        for num in range(6):
            random_num = random.randint(0, 9)
            str_code += str(random_num)

        check_room = QuizSession.objects.filter(code= str_code).first()

        if not check_room:
            break

    return str_code


def get_or_create_room(quiz, mentor):
    room = QuizSession.objects.filter(quiz=quiz, mentor=mentor, status="lobby").first()

    if room:
        return room

    while True:
        try:
            room = QuizSession.objects.create(quiz = quiz, mentor = mentor, code = generate_code())
            return room
        except IntegrityError:
            continue

def join_room(code, student):
    clean_code = code.replace(" ", "")
    open_statuses = [QuizSession.STATUS_LOBBY, QuizSession.STATUS_STARTED]
    room = QuizSession.objects.filter(code = clean_code, status__in = open_statuses).first()

    if not room:
        return None

    attempt = QuizAttempt.objects.filter(session = room, student = student).first()

    if not attempt:
        QuizAttempt.objects.create(quiz = room.quiz, student = student, session = room)

    return room


def get_room_page(room, role):
    pages = {
        QuizSession.STATUS_LOBBY: "lobby",
        QuizSession.STATUS_STARTED: "question",
        QuizSession.STATUS_FINISHED: "finish",
    }

    page = pages.get(room.status, "lobby")

    return f"{role}_{page}"


def student_waits_next(room, student):
    if room.status != QuizSession.STATUS_STARTED:
        return False

    if room.time_left > 0:
        return False

    attempt = QuizAttempt.objects.filter(session = room, student = student).first()

    if attempt is None:
        return False

    if room.question_opened_at is not None and attempt.started_at < room.question_opened_at:
        return False

    has_answer = AttemptAnswer.objects.filter(attempt = attempt, question = room.current_question).exists()

    return not has_answer


def get_student_page(room, student):
    if student_waits_next(room, student):
        return "student_lobby"

    return get_room_page(room, "student")


def get_room_state(room, role, student = None):
    if student is not None:
        page = get_student_page(room, student)
    else:
        page = get_room_page(room, role)

    return {
        "action": "state",
        "status": room.status,
        "question_number": room.question_number,
        "question_index": room.current_question_index,
        "total": room.quiz.questions.count(),
        "time_left": room.time_left,
        "paused": room.question_paused_at is not None,
        "url": reverse(page, args = [room.id]),
    }