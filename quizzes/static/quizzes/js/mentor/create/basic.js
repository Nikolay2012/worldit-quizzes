const coverZone = document.querySelector(".quiz-cover-zone")
const coverInput = document.querySelector(".quiz-cover-input")
const coverPreview = document.querySelector(".quiz-cover-preview")

const importZone = document.querySelector(".quiz-import-zone")
const importInput = document.querySelector("#import-file")
const importName = document.querySelector(".quiz-import-name")
const importRemoveButton = document.querySelector(".quiz-import-remove")
const importError = document.querySelector(".quiz-import-error")

const titleInput = document.querySelector("#id_title")
const descriptionInput = document.querySelector("#id_description")
const courseSelect = document.querySelector("#id_course")
const previewQuestionSelect = document.querySelector("#id_preview_question")

const cardTile = document.querySelector(".quiz-preview .quiz-item-tile")
const cardImage = document.querySelector(".quiz-preview-image")
const cardCode = document.querySelector(".quiz-preview-code")
const cardTitle = document.querySelector(".quiz-preview-title")
const cardDescription = document.querySelector(".quiz-preview-desc")
const cardLevel = document.querySelector(".quiz-preview-level")

const PREVIEW_CODE_LIMIT = 24


function shortText(text, limit) {
    if (text.length <= limit) {
        return text
    }

    return text.slice(0, limit - 1) + "…"
}


function updateCardCode() {
    const option = previewQuestionSelect.options[previewQuestionSelect.selectedIndex]
    let text = ""

    if (option && option.dataset.preview) {
        text = option.dataset.preview
    }

    if (!text) {
        text = titleInput.value.trim()
    }

    if (!text) {
        text = "Назва вікторини"
    }

    cardCode.textContent = shortText(text, PREVIEW_CODE_LIMIT)
}


function updateCardTitle() {
    const text = titleInput.value.trim()

    cardTitle.textContent = text ? text : "Назва вікторини"
    updateCardCode()
}


function updateCardDescription() {
    const text = descriptionInput.value.trim()

    cardDescription.textContent = text ? text : "Опис ще не додано"
}


function updateCardLevel() {
    const option = courseSelect.options[courseSelect.selectedIndex]

    cardLevel.textContent = option && courseSelect.value ? option.textContent : ""
}


function showCardImage(src) {
    cardImage.src = src
    cardTile.classList.add("has-image")
}


function showCoverPreview() {
    const file = coverInput.files[0]

    if (!file) {
        return
    }

    if (!file.type.startsWith("image/")) {
        coverInput.value = ""
        return
    }

    const reader = new FileReader()

    reader.addEventListener("load", () => {
        coverPreview.src = reader.result
        coverZone.classList.add("has-image")
        showCardImage(reader.result)
    })

    reader.readAsDataURL(file)
}


coverInput.addEventListener("change", showCoverPreview)

coverZone.addEventListener("dragenter", () => {
    coverZone.classList.add("drag-over")
})

coverZone.addEventListener("dragleave", () => {
    coverZone.classList.remove("drag-over")
})

coverZone.addEventListener("drop", () => {
    coverZone.classList.remove("drag-over")
})


function showImportFile() {
    const file = importInput.files[0]

    importError.textContent = ""

    if (!file) {
        return
    }

    if (!file.name.toLowerCase().endsWith(".csv")) {
        importInput.value = ""
        importName.textContent = ""
        importZone.classList.remove("has-file")
        importError.textContent = "Можна завантажити лише файл формату .csv"
        return
    }

    importName.textContent = file.name
    importZone.classList.add("has-file")
}


function removeImportFile() {
    importInput.value = ""
    importName.textContent = ""
    importZone.classList.remove("has-file")
    importError.textContent = ""
}


importInput.addEventListener("change", showImportFile)
importRemoveButton.addEventListener("click", removeImportFile)

importZone.addEventListener("dragenter", () => {
    importZone.classList.add("drag-over")
})

importZone.addEventListener("dragleave", () => {
    importZone.classList.remove("drag-over")
})

importZone.addEventListener("drop", () => {
    importZone.classList.remove("drag-over")
})


function clearFieldError(event) {
    const field = event.target.closest(".quiz-field")

    if (!field) {
        return
    }

    const box = field.querySelector(".quiz-field-box")

    if (box) {
        box.classList.remove("has-error")
    }

    field.querySelectorAll(".quiz-field-error").forEach((error) => {
        error.remove()
    })
}


document.querySelectorAll(".quiz-input, .quiz-select, .quiz-textarea").forEach((control) => {
    control.addEventListener("input", clearFieldError)
    control.addEventListener("change", clearFieldError)
})


titleInput.addEventListener("input", updateCardTitle)
descriptionInput.addEventListener("input", updateCardDescription)
courseSelect.addEventListener("change", updateCardLevel)
previewQuestionSelect.addEventListener("change", updateCardCode)

if (cardImage.getAttribute("src")) {
    cardTile.classList.add("has-image")
}

updateCardTitle()
updateCardDescription()
updateCardLevel()