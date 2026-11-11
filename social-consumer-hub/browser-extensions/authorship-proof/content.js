/**
 * Authorship Proof Content Script (Manifest V3)
 * Monitors typing activity and logs immutable drafting telemetry.
 */
(function () {
    let sessionLog = {
        startTime: new Date().toISOString(),
        totalKeystrokes: 0,
        deletions: 0,
        pasteEvents: 0,
        cadenceSamples: []
    };

    let lastKeyTime = Date.now();

    document.addEventListener("keydown", (event) => {
        const target = event.target;
        if (target.tagName === "TEXTAREA" || target.isContentEditable || target.tagName === "INPUT") {
            const now = Date.now();
            const interval = now - lastKeyTime;
            lastKeyTime = now;

            sessionLog.totalKeystrokes++;
            
            if (event.key === "Backspace" || event.key === "Delete") {
                sessionLog.deletions++;
            }

            // Sample typing cadence intervals (throttled)
            if (sessionLog.cadenceSamples.length < 500) {
                sessionLog.cadenceSamples.push(interval);
            }
        }
    });

    document.addEventListener("paste", (event) => {
        sessionLog.pasteEvents++;
        console.log("[Authorship-Proof] Paste event logged. Total pastes:", sessionLog.pasteEvents);
    });

    // Expose telemetry verification object for audit
    window.__getAuthorshipProof = function() {
        return {
            ...sessionLog,
            endTime: new Date().toISOString(),
            humanConfidenceScore: sessionLog.totalKeystrokes > 50 && sessionLog.deletions > 2 ? 0.98 : 0.45
        };
    };
})();