const editorForm = document.querySelector(".qe")
const csrfToken = document.querySelector("input[name='csrfmiddlewaretoken']").value
const questionNumber = document.querySelector("#question-number")
const quizStatus = document.querySelector("#quiz-status")
const saveStatus = document.querySelector("#save-status")
const actionButtons = document.querySelectorAll("button[type='submit'][name='action']")
const typeSelect = document.querySelector("#id_type")
const headHint = document.querySelector(".qe-head-hint")
const choiceHint = document.querySelector(".qe-choice-hint")
const choiceBlock = document.querySelector(".qe-choice-block")
const inputBlocks = document.querySelectorAll(".qe-input-block")
const answersList = document.querySelector("#answers-list")
const addAnswerButton = document.querySelector("#add-answer")
const answerTemplate = document.querySelector("#answer-template")
const alternativesList = document.querySelector("#alternatives-list")
const addAlternativeButton = document.querySelector("#add-alternative")
const alternativeTemplate = document.querySelector("#alternative-template")
const correctTextInput = document.querySelector("#correct-text")
const previewLetters = document.querySelector("#preview-letters")
const timeSelect = document.querySelector("#id_time_limit")
const timeSelectBox = document.querySelector(".qe-time-select")
const timeCustomBox = document.querySelector(".qe-time-custom")
const customTimeInput = document.querySelector("#id_custom_time")
const timeBackButton = document.querySelector(".qe-time-back")
const imageInput = document.querySelector("#id_image")
const imageZone = document.querySelector(".qe-image-zone")
const imagePreview = document.querySelector(".qe-image-preview")
const imageRemoveButton = document.querySelector(".qe-image-remove")
const removeImageInput = document.querySelector("#remove-image")
const imageError = document.querySelector("[data-error='image']")

const MAX_ANSWERS = Number(editorForm.dataset.maxAnswers)
const MIN_ANSWERS = 2
const TYPE_ONE = "one_answer"
const TYPE_MANY = "many_answers"
const TYPE_INPUT = "input_gap"
const ANSWER_LETTERS = ["A", "B", "C", "D"]
const CUSTOM_TIME = "custom"
const IMAGE_TYPES = ["image/jpeg", "image/png"]
const IMAGE_MAX_SIZE = 5 * 1024 * 1024

let lastTimeValue = timeSelect.value === CUSTOM_TIME ? "30" : timeSelect.value


function isInputType() {
    return typeSelect.value === TYPE_INPUT
}


function isManyType() {
    return typeSelect.value === TYPE_MANY
}


function getAnswerRows() {
    return answersList.querySelectorAll(".qe-answer")
}


function updateAnswerMarks() {
    const rows = getAnswerRows()

    rows.forEach((row, index) => {
        const mark = row.querySelector(".qe-answer-mark")
        const letter = row.querySelector(".qe-answer-letter")
        const input = row.querySelector(".qe-input")
        const removeButton = row.querySelector(".qe-answer-remove")

        letter.textContent = `${ANSWER_LETTERS[index]}.`
        mark.value = index
        mark.type = isManyType() ? "checkbox" : "radio"
        mark.classList.toggle("many", isManyType())
        input.classList.toggle("correct", mark.checked)
        removeButton.disabled = rows.length <= MIN_ANSWERS
    })

    addAnswerButton.style.display = rows.length >= MAX_ANSWERS ? "none" : ""
}


function updateBlocks() {
    const inputType = isInputType()

    choiceBlock.style.display = inputType ? "none" : ""

    inputBlocks.forEach((block) => {
        block.style.display = inputType ? "" : "none"
    })

    headHint.textContent = inputType ? headHint.dataset.input : headHint.dataset.choice
    choiceHint.textContent = isManyType() ? choiceHint.dataset.many : choiceHint.dataset.one

    updateAnswerMarks()
    updatePreview()
}


function updatePreview() {
    const text = correctTextInput.value.replace(/\s+/g, "")
    const letters = text.split("")

    previewLetters.innerHTML = ""

    letters.forEach((letter) => {
        const tile = document.createElement("div")
        tile.className = "qe-letter"
        tile.textContent = letter
        previewLetters.appendChild(tile)
    })
}


function updateTimeField() {
    const isCustom = timeSelect.value === CUSTOM_TIME

    timeSelectBox.style.display = isCustom ? "none" : "flex"
    timeCustomBox.style.display = isCustom ? "flex" : "none"
}


function changeTime() {
    if (timeSelect.value !== CUSTOM_TIME) {
        lastTimeValue = timeSelect.value
    }

    updateTimeField()

    if (timeSelect.value === CUSTOM_TIME) {
        customTimeInput.focus()
    }
}


function backToTimeList() {
    timeSelect.value = lastTimeValue
    customTimeInput.value = ""
    updateTimeField()
}


function showImagePreview() {
    const file = imageInput.files[0]

    imageError.textContent = ""

    if (!file) {
        return
    }

    if (!IMAGE_TYPES.includes(file.type)) {
        imageInput.value = ""
        imageError.textContent = "Оберіть зображення у форматі JPG або PNG"
        return
    }

    if (file.size > IMAGE_MAX_SIZE) {
        imageInput.value = ""
        imageError.textContent = "Розмір зображення — до 5 МБ"
        return
    }

    const reader = new FileReader()

    reader.addEventListener("load", () => {
        imagePreview.src = reader.result
        imageZone.classList.add("has-image")
        removeImageInput.value = "0"
    })

    reader.readAsDataURL(file)
}


function removeImage() {
    imageInput.value = ""
    imagePreview.removeAttribute("src")
    imageZone.classList.remove("has-image")
    removeImageInput.value = "1"
    imageError.textContent = ""
}


function addAnswer() {
    if (getAnswerRows().length >= MAX_ANSWERS) {
        return
    }

    const row = answerTemplate.content.firstElementChild.cloneNode(true)
    answersList.appendChild(row)
    bindAnswerRow(row)
    updateAnswerMarks()
    row.querySelector(".qe-input").focus()
}


function addAlternative() {
    const row = alternativeTemplate.content.firstElementChild.cloneNode(true)
    alternativesList.appendChild(row)
    bindRemoveButton(row)
    row.querySelector(".qe-input").focus()
}


function bindRemoveButton(row) {
    const removeButton = row.querySelector(".qe-answer-remove")

    removeButton.addEventListener("click", () => {
        if (answersList.contains(row) && getAnswerRows().length <= MIN_ANSWERS) {
            return
        }

        row.remove()
        updateAnswerMarks()
    })
}


function bindAnswerRow(row) {
    const mark = row.querySelector(".qe-answer-mark")

    mark.addEventListener("change", updateAnswerMarks)
    bindRemoveButton(row)
}


function clearErrors() {
    editorForm.querySelectorAll("[data-error]").forEach((error) => {
        error.textContent = ""
    })

    editorForm.querySelectorAll(".qe-input.has-error").forEach((input) => {
        input.classList.remove("has-error")
    })
}


function showErrors(errors) {
    for (const name in errors) {
        const error = editorForm.querySelector(`[data-error='${name}']`)

        if (error) {
            error.textContent = errors[name]
        }
    }

    if (errors.text) {
        document.querySelector("#id_text").classList.add("has-error")
    }

    if (errors.custom_time) {
        customTimeInput.classList.add("has-error")
    }
}


function setButtonsDisabled(disabled) {
    actionButtons.forEach((button) => {
        button.disabled = disabled
    })
}


async function saveQuestion(event) {
    event.preventDefault()

    const formData = new FormData(editorForm)
    formData.append("action", event.submitter.value)

    clearErrors()
    setButtonsDisabled(true)
    saveStatus.textContent = "Зберігаємо…"

    let data = null

    try {
        const response = await fetch(editorForm.dataset.url, {
            method: "POST",
            headers: { "X-CSRFToken": csrfToken },
            body: formData,
        })

        data = await response.json()
    } catch (error) {
        data = { success: false, errors: { form: "Не вдалося зберегти. Перевірте з'єднання і спробуйте ще раз." } }
    }

    setButtonsDisabled(false)

    if (!data.success) {
        saveStatus.textContent = ""
        showErrors(data.errors)
        return
    }

    if (data.url) {
        window.location.href = data.url
        return
    }

    imageInput.value = ""

    editorForm.dataset.url = data.edit_url
    window.history.replaceState(null, "", data.edit_url)

    questionNumber.textContent = `Запитання ${data.number}`
    quizStatus.textContent = data.status
    saveStatus.textContent = "Чернетку збережено"
}


editorForm.addEventListener("submit", saveQuestion)

getAnswerRows().forEach(bindAnswerRow)
alternativesList.querySelectorAll(".qe-answer").forEach(bindRemoveButton)

typeSelect.addEventListener("change", updateBlocks)
addAnswerButton.addEventListener("click", addAnswer)
addAlternativeButton.addEventListener("click", addAlternative)
correctTextInput.addEventListener("input", updatePreview)
timeSelect.addEventListener("change", changeTime)
timeBackButton.addEventListener("click", backToTimeList)
imageInput.addEventListener("change", showImagePreview)
imageRemoveButton.addEventListener("click", removeImage)

imageZone.addEventListener("dragenter", () => {
    imageZone.classList.add("drag-over")
})

imageZone.addEventListener("dragleave", () => {
    imageZone.classList.remove("drag-over")
})

imageZone.addEventListener("drop", () => {
    imageZone.classList.remove("drag-over")
})

updateBlocks()
updateTimeField()