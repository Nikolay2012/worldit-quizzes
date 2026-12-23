from django import forms

from courses.models import Course
from .models import Quiz, Question


TIME_LIMIT_CHOICES = [
    (20, "20 секунд на відповідь"),
    (30, "30 секунд на відповідь"),
    (60, "60 секунд на відповідь"),
    (90, "90 секунд на відповідь"),
]

QUESTION_TYPE_CHOICES = [
    (Question.TYPE_ONE, "Одна правильна відповідь"),
    (Question.TYPE_MANY, "Кілька правильних відповідей"),
    (Question.TYPE_INPUT, "Скласти слово з літер"),
]


class CourseChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, course):
        return course.name


class PreviewQuestionSelect(forms.Select):
    def create_option(self, name, value, label, selected, index, subindex = None, attrs = None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)

        if value:
            option["attrs"]["data-preview"] = value.instance.preview_text

        return option


class PreviewQuestionField(forms.ModelChoiceField):
    def label_from_instance(self, question):
        return f"Питання {question.order_number} — {question.text}"


class QuizBasicForm(forms.ModelForm):
    course = CourseChoiceField(
        queryset = Course.objects.all(),
        required = True,
        empty_label = "",
        label = "Категорія",
        error_messages = {"required": "Оберіть категорію"},
        widget = forms.Select(attrs = {"class": "quiz-select"}),
    )
    preview_question = PreviewQuestionField(
        queryset = Question.objects.none(),
        required = False,
        empty_label = "",
        label = "Відповіді на картці",
        widget = PreviewQuestionSelect(attrs = {"class": "quiz-select"}),
    )

    class Meta:
        model = Quiz
        fields = ["title", "course", "preview_question", "description", "image"]
        labels = {
            "title": "Назва вікторини",
            "description": "Опис",
            "image": "Обкладинка",
        }
        error_messages = {
            "title": {"required": "Введіть назву вікторини"},
        }
        widgets = {
            "title": forms.TextInput(attrs = {
                "class": "quiz-input",
                "placeholder": " ",
                "maxlength": 255,
                "autocomplete": "off",
            }),
            "description": forms.Textarea(attrs = {
                "class": "quiz-textarea",
                "placeholder": "Коротко розкажіть про тему та мету вікторини…",
                "rows": 3,
            }),
            "image": forms.FileInput(attrs = {
                "class": "quiz-cover-input",
                "accept": "image/*",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.pk:
            self.fields["preview_question"].queryset = self.instance.questions.prefetch_related("answers")

    def clean_title(self):
        title = self.cleaned_data["title"].strip()

        if not title:
            raise forms.ValidationError("Введіть назву вікторини")

        return title


class QuestionForm(forms.ModelForm):
    type = forms.ChoiceField(
        choices = QUESTION_TYPE_CHOICES,
        widget = forms.Select(attrs = {"class": "qe-select"}),
    )
    time_limit = forms.TypedChoiceField(
        choices = TIME_LIMIT_CHOICES,
        coerce = int,
        initial = 30,
        widget = forms.Select(attrs = {"class": "qe-select"}),
    )

    class Meta:
        model = Question
        fields = ["text", "type", "time_limit"]
        error_messages = {
            "text": {"required": "Введіть текст запитання"},
        }
        widgets = {
            "text": forms.TextInput(attrs = {
                "class": "qe-input",
                "placeholder": "Введіть текст запитання",
                "autocomplete": "off",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        current_limit = self.instance.time_limit
        known_limits = [value for value, label in TIME_LIMIT_CHOICES]

        if self.instance.pk and current_limit not in known_limits:
            self.fields["time_limit"].choices = TIME_LIMIT_CHOICES + [(current_limit, f"{current_limit} секунд на відповідь")]

    def clean_text(self):
        text = self.cleaned_data["text"].strip()

        if not text:
            raise forms.ValidationError("Введіть текст запитання")

        return text