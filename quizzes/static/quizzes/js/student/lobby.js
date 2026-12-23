const lobbyBlock = document.querySelector(".lobby")

roomSocket.addEventListener("message", (event) => {
    const data = JSON.parse(event.data)

    if (data.action == "quiz_started") {
        window.location.href = data.url
    }

    if (data.action == "next_question") {
        window.location.href = lobbyBlock.dataset.questionUrl
    }

    if (data.action == "finished") {
        window.location.href = lobbyBlock.dataset.finishUrl
    }
})