/**
 * Song Recognition Content Script (Manifest V3)
 * Inspects active media elements on the page to extract audio tracks for identification.
 */
(function () {
    function inspectPageAudio() {
        const mediaElements = document.querySelectorAll("video, audio");
        console.log(`[Song-Recognition] Found ${mediaElements.length} active media element(s) on page.`);

        mediaElements.forEach((media, index) => {
            if (!media.paused) {
                console.log(`[Song-Recognition] Media element #${index} is actively playing. Ready for audio fingerprinting.`);
            }
        });
    }

    // Trigger check on user request or page interaction
    window.addEventListener("click", () => {
        inspectPageAudio();
    }, { once: true });
})();