/**
 * AI Content Blocker Content Script (Manifest V3)
 * Removes elements identified as AI summaries, promotional floating widgets, or clutter.
 */
(function () {
    function purgeAiClutter() {
        // Target common selectors used for AI summaries and floating widgets
        const selectorsToStrip = [
            "[class*='ai-summary']",
            "[id*='ai-generated']",
            "aside.ai-recommendations",
            ".floating-promo-widget"
        ];

        selectorsToStrip.forEach(selector => {
            document.querySelectorAll(selector).forEach(el => {
                console.log("[AI-Blocker] Stripping clutter element:", el);
                el.remove();
            });
        });
    }

    window.addEventListener("DOMContentLoaded", () => {
        purgeAiClutter();
        
        // Observe dynamic DOM insertions
        const observer = new MutationObserver(() => {
            purgeAiClutter();
        });
        observer.observe(document.body, { childList: true, subtree: true });
    });
})();