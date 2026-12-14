const mobileLobby = document.querySelector(".lobby")
const mobilePanelButton = document.querySelector(".mobile-panel-btn")
const mobilePanelBack = document.querySelector(".mobile-panel-back")


const MODAL_CLOSE_TIME = 600


function scrollPageToTop() {
    window.scrollTo(0, 0)
    document.body.scrollTop = 0
    document.documentElement.scrollTop = 0

    const cover = document.getElementById("modalCover")

    if (cover) {
        cover.style.top = "0px"
    }
}


function scrollPageToTopAfterModal() {
    scrollPageToTop()
    setTimeout(scrollPageToTop, MODAL_CLOSE_TIME)
}


function showMobilePanel() {
    mobileLobby.classList.add("show-panel")
    scrollPageToTop()
}


function hideMobilePanel() {
    mobileLobby.classList.remove("show-panel")
    scrollPageToTop()
}


mobilePanelButton.addEventListener("click", showMobilePanel)
mobilePanelBack.addEventListener("click", hideMobilePanel)

document.addEventListener("question:changed", () => {
    mobileLobby.classList.remove("show-panel")
    scrollPageToTopAfterModal()
})