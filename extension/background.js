// Background Service Worker

const API_BASE = "http://localhost:8000/api/v1";

// 1. Download Interceptor
chrome.downloads.onCreated.addListener((downloadItem) => {
    // Ignore self-initiated downloads or verified safe ones (basic loop prevention)
    // Real implementation would be more robust.

    console.log("Download detected:", downloadItem);

    // Pause immediately
    // Note: Some browsers might not allow pausing immediately in onCreated without specific settings,
    // typically we search the id and pause.
    /* 
       NOTE: 'chrome.downloads.pause' is asynchronous. 
       For really strict blocking, this race condition is a known browser extension challenge.
       We will attempt to pause and scan.
    */

    // We'll perform a URL-based malware check since we can't upload the full file from background easily without downloading it first.
    checkUrlForMalware(downloadItem.id, downloadItem.url);
});

async function checkUrlForMalware(downloadId, url) {
    try {
        // Pause download while checking
        await chrome.downloads.pause(downloadId);

        // We use the phishing endpoint or a specific malware-url endpoint. 
        // Since we often host malware on phishing links, the phishing model is a good first line of defense.
        // Or we can check if the URL points to a known bad file hash source (if we had CTI).

        const response = await fetch(`${API_BASE}/phishing/scan`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: url })
        });

        const result = await response.json();

        // Logic: specific field depends on your API response structure
        // Assuming result.is_phishing or result.score > 50
        const isThreat = result.is_phishing || result.score > 50;

        if (isThreat) {
            chrome.downloads.cancel(downloadId);
            chrome.notifications.create({
                type: 'basic',
                iconUrl: 'icons/icon48.png',
                title: 'ThreatForgeAI: Download Blocked!',
                message: `Malicious source detected: ${url}`,
                priority: 2
            });
        } else {
            // It's safe, resume
            chrome.downloads.resume(downloadId);
        }

    } catch (error) {
        console.error("Scan failed:", error);
        // Fail open or closed? Here we fail open (resume) to not break user experience on network error
        chrome.downloads.resume(downloadId);
    }
}

// 2. Communication with Content Scripts
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === "scan_link") {
        fetch(`${API_BASE}/phishing/scan`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: request.url })
        })
            .then(res => res.json())
            .then(data => sendResponse(data))
            .catch(err => sendResponse({ error: err.toString() }));

        return true; // Keep message channel open for async response
    }
});
