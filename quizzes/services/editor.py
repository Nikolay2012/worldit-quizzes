from ..models import Question, Answer


MAX_ANSWERS = 4


def get_answers_from_post(post, question_type):
    if question_type == Question.TYPE_INPUT:
        correct_text = post.get("correct_text", "").strip()

        alternatives = []
        for text in post.getlist("alternative_text"):
            text = text.strip()

            if text:
                alternatives.append(text)

        return {"correct_text": correct_text, "alternatives": alternatives}

    correct_indexes = post.getlist("answer_correct")

    answers = []
    for index, text in enumerate(post.getlist("answer_text")):
        text = text.strip()

        if not text:
            continue

        answers.append({
            "text": text,
            "is_correct": str(index) in correct_indexes,
        })

    return {"answers": answers[:MAX_ANSWERS]}


def validate_answers(data, question_type):
    if question_type == Question.TYPE_INPUT:
        if not data["correct_text"]:
            return "Введіть правильну відповідь"

        return None

    answers = data["answers"]

    if len(answers) < 2:
        return "Додайте щонайменше два варіанти відповіді"

    correct_count = 0
    for answer in answers:
        if answer["is_correct"]:
            correct_count += 1

    if question_type == Question.TYPE_ONE and correct_count != 1:
        return "Позначте одну правильну відповідь"

    if question_type == Question.TYPE_MANY and correct_count == 0:
        return "Позначте хоча б одну правильну відповідь"

    return None


def save_answers(question, data):
    question.answers.all().delete()

    if question.type == Question.TYPE_INPUT:
        texts = [data["correct_text"]] + data["alternatives"]

        for index, text in enumerate(texts):
            Answer.objects.create(
                question = question,
                text = text,
                is_correct = True,
                order_number = index + 1,
            )

        return

    for index, answer in enumerate(data["answers"]):
        Answer.objects.create(
            question = question,
            text = answer["text"],
            is_correct = answer["is_correct"],
            order_number = index + 1,
        )


def get_answers_for_form(question):
    if question is None:
        return {
            "answers": [{"text": "", "is_correct": False}, {"text": "", "is_correct": False}],
            "correct_text": "",
            "alternatives": [],
        }

    answers = list(question.answers.all())

    if question.type == Question.TYPE_INPUT:
        correct_text = answers[0].text if answers else ""
        alternatives = [answer.text for answer in answers[1:]]

        return {
            "answers": [{"text": "", "is_correct": False}, {"text": "", "is_correct": False}],
            "correct_text": correct_text,
            "alternatives": alternatives,
        }

    rows = [{"text": answer.text, "is_correct": answer.is_correct} for answer in answers]

    while len(rows) < 2:
        rows.append({"text": "", "is_correct": False})

    return {"answers": rows, "correct_text": "", "alternatives": []}