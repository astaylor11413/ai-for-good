/**
 * Toxic Checker Content Script (Manifest V3)
 * Scans DOM text nodes for flagged toxic compounds and injects a warning banner.
 */
(function () {
    const TOXIC_KEYWORDS = [
        "lead", "formaldehyde", "phthalates", "parabens", 
        "cadmium", "asbestos", "bpa", "coal tar", "toluene"
    ];

    function scanPageForToxins() {
        const bodyText = document.body.innerText.toLowerCase();
        const detected = TOXIC_KEYWORDS.filter(keyword => bodyText.includes(keyword));

        if (detected.length > 0 && !document.getElementById("toxic-alert-banner")) {
            console.warn("[Toxic-Checker] Flagged compounds detected:", detected);
            injectWarningBanner(detected);
        }
    }

    function injectWarningBanner(compounds) {
        const banner = document.createElement("div");
        banner.id = "toxic-alert-banner";
        banner.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            background-color: #d9534f;
            color: white;
            padding: 12px;
            text-align: center;
            font-family: sans-serif;
            font-weight: bold;
            z-index: 999999;
            box-shadow: 0 2px 5px rgba(0,0,0,0.3);
        `;
        banner.innerHTML = `⚠️ SAFETY WARNING: Potential flagged substances detected on this page: <span style="text-decoration: underline;">${compounds.join(", ")}</span>`;
        
        document.body.prepend(banner);
    }

    // Run scan after DOM content loads
    window.addEventListener("DOMContentLoaded", () => {
        setTimeout(scanPageForToxins, 1500);
    });
})();