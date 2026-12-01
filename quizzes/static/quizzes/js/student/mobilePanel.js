const mobileLobby = document.querySelector(".lobby")
const mobilePanelButton = document.querySelector(".mobile-panel-btn")
const mobilePanelBack = document.querySelector(".mobile-panel-back")


function scrollPageToTop() {
    document.body.scrollTop = 0
    document.documentElement.scrollTop = 0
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
})