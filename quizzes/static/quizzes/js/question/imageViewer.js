const questionImage = document.querySelector(".question-image")
const imageViewer = document.querySelector(".image-viewer")
const imageViewerPicture = document.querySelector(".image-viewer-picture")
const imageViewerClose = document.querySelector(".image-viewer-close")


function openImageViewer() {
    if (!questionImage.getAttribute("src")) {
        return
    }

    imageViewerPicture.src = questionImage.src
    imageViewer.classList.add("open")
    document.body.classList.add("not-scroll")
}


function closeImageViewer() {
    imageViewer.classList.remove("open")
    document.body.classList.remove("not-scroll")
}


if (questionImage) {
    questionImage.addEventListener("click", openImageViewer)
}

imageViewerClose.addEventListener("click", closeImageViewer)

imageViewer.addEventListener("click", (event) => {
    if (event.target === imageViewer) {
        closeImageViewer()
    }
})

document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
        closeImageViewer()
    }
})