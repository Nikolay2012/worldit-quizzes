from django import forms

from courses.models import Course
from .models import Quiz, Question


TIME_LIMIT_CHOICES = [
    (20, "20 секунд на відповідь"),
    (30, "30 секунд на відповідь"),
    (60, "60 секунд на відповідь"),
    (90, "90 секунд на відповідь"),
]

CUSTOM_TIME = "custom"
MIN_CUSTOM_TIME = 5
MAX_CUSTOM_TIME = 600

QUESTION_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png"]
QUESTION_IMAGE_MAX_SIZE = 5 * 1024 * 1024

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
    time_limit = forms.ChoiceField(
        choices = TIME_LIMIT_CHOICES + [(CUSTOM_TIME, "Ввести час вручну")],
        initial = 30,
        widget = forms.Select(attrs = {"class": "qe-select"}),
    )
    custom_time = forms.IntegerField(
        required = False,
        error_messages = {"invalid": "Введіть ціле число секунд"},
        widget = forms.NumberInput(attrs = {
            "class": "qe-input qe-time-input",
            "placeholder": "Кількість секунд",
            "min": MIN_CUSTOM_TIME,
            "max": MAX_CUSTOM_TIME,
        }),
    )
    image = forms.ImageField(
        required = False,
        error_messages = {"invalid_image": "Файл не є зображенням"},
        widget = forms.FileInput(attrs = {
            "class": "qe-image-input",
            "accept": ".jpg,.jpeg,.png",
        }),
    )

    class Meta:
        model = Question
        fields = ["text", "type", "time_limit", "image"]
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
            self.initial["time_limit"] = CUSTOM_TIME
            self.initial["custom_time"] = current_limit

    def clean_text(self):
        text = self.cleaned_data["text"].strip()

        if not text:
            raise forms.ValidationError("Введіть текст запитання")

        return text

    def clean_image(self):
        image = self.cleaned_data.get("image")

        if "image" not in self.files:
            return image

        extension = image.name.rsplit(".", 1)[-1].lower()

        if extension not in QUESTION_IMAGE_EXTENSIONS:
            raise forms.ValidationError("Оберіть зображення у форматі JPG або PNG")

        if image.size > QUESTION_IMAGE_MAX_SIZE:
            raise forms.ValidationError("Розмір зображення — до 5 МБ")

        return image

    def clean(self):
        cleaned_data = super().clean()
        time_limit = cleaned_data.get("time_limit")

        if self.data.get("remove_image") == "1" and "image" not in self.files:
            cleaned_data["image"] = False

        if time_limit is None:
            return cleaned_data

        if time_limit != CUSTOM_TIME:
            cleaned_data["time_limit"] = int(time_limit)
            return cleaned_data

        del cleaned_data["time_limit"]

        if "custom_time" in self.errors:
            return cleaned_data

        custom_time = cleaned_data.get("custom_time")

        if custom_time is None:
            self.add_error("custom_time", "Введіть час у секундах")
            return cleaned_data

        if custom_time < MIN_CUSTOM_TIME or custom_time > MAX_CUSTOM_TIME:
            self.add_error("custom_time", f"Час має бути від {MIN_CUSTOM_TIME} до {MAX_CUSTOM_TIME} секунд")
            return cleaned_data

        cleaned_data["time_limit"] = custom_time

        return cleaned_data