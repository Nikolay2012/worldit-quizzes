const perPageSelect = document.querySelector(".quiz-per-page-select")


function changePerPage() {
    const url = new URL(window.location.href)

    url.searchParams.set("per_page", perPageSelect.value)
    url.searchParams.set("page", "1")

    window.location.href = url.toString()
}


function closeAllMenus() {
    document.querySelectorAll(".quiz-item-menu.open").forEach((menu) => {
        menu.classList.remove("open")
    })
}


function toggleMenu(event) {
    event.stopPropagation()

    const menu = event.currentTarget.closest(".quiz-item-menu")
    const isOpen = menu.classList.contains("open")

    closeAllMenus()

    if (!isOpen) {
        menu.classList.add("open")
    }
}


function confirmDelete(event) {
    const confirmed = confirm("Видалити цю вікторину? Дію не можна скасувати.")

    if (!confirmed) {
        event.preventDefault()
    }
}


if (perPageSelect) {
    perPageSelect.addEventListener("change", changePerPage)
}

document.querySelectorAll(".quiz-item-more").forEach((button) => {
    button.addEventListener("click", toggleMenu)
})

document.querySelectorAll(".quiz-item-delete-form").forEach((form) => {
    form.addEventListener("submit", confirmDelete)
})

document.addEventListener("click", closeAllMenus)