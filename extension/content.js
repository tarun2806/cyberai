// Content Script for Email Providers

console.log("ThreatForgeAI Sentinel Active on this page.");

function scanLinks() {
    const links = document.querySelectorAll('a');

    links.forEach(link => {
        // Skip already scanned or internal links
        if (link.dataset.tfScanned === "true" || !link.href.startsWith("http")) return;

        link.dataset.tfScanned = "true";

        // Send to background for scanning
        chrome.runtime.sendMessage({
            action: "scan_link",
            url: link.href
        }, (response) => {
            if (response && (response.is_phishing || response.score > 50)) {
                // Determine severity
                const isHighRisk = response.confidence > 0.8;

                // Styling
                link.style.border = "2px solid #ff0055";
                link.style.backgroundColor = "rgba(255, 0, 85, 0.1)";
                link.style.color = "#ff0055";
                link.style.borderRadius = "4px";
                link.style.padding = "2px 4px";
                link.title = `ThreatForgeAI Warning: Phishing Detected! Confidence: ${(response.confidence * 100).toFixed(1)}%`;

                // Disable click
                link.addEventListener('click', (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    alert("ThreatForgeAI Blocked this link!\n\nReason: " + (response.reason || "Phishing Verification Failed"));
                }, true);
            }
        });
    });
}

// Observe DOM changes (Email apps are SPAs and load content dynamically)
const observer = new MutationObserver((mutations) => {
    // Debounce processing could be added here for performance
    scanLinks();
});

observer.observe(document.body, {
    childList: true,
    subtree: true
});

// Initial scan
setTimeout(scanLinks, 1000);
