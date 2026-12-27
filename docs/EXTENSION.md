
# ThreatForgeAI - Browser Extension Integration Plan

To achieve "Automatic Detection" where downloads and emails are scanned without user intervention, you must move beyond a simple website. You need a **Browser Extension** or **OS-Level Agent**.

## Why?
Websites cannot see what you are doing in other tabs (Gmail) or intercept your downloads due to browser sandboxing security. A browser extension HAS these permissions.

## Architecture

1.  **Browser Extension (Client)**:
    *   **Email Guard**: Uses `content_scripts` to inject into Gmail/Outlook. It parses the DOM for links and sends them to your `http://localhost:8000/api/v1/phishing/scan` API in the background.
    *   **Download Interceptor**: Uses the `chrome.downloads` API to pause any download, send the file URL (or hash) to your Malware API, and only resume the download if the verdict is "Clean".
    *   **Visuals**: Draws a red/green border around emails or download items based on the API result.

2.  **Existing Backend (Server)**:
    *   Your current FastAPI backend is perfect for this. It acts as the "Brain" while the extension acts as the "Eyes".

## Implementation Steps

### Step 1: Create Extension Manifest (`manifest.json`)
We need to define permissions:
```json
{
  "name": "ThreatForgeAI Sentinel",
  "version": "1.0",
  "manifest_version": 3,
  "permissions": [
    "downloads",      // To intercept downloads
    "activeTab",      // To scan current page
    "scripting"       // To inject warnings into Gmail
  ],
  "host_permissions": [
    "http://localhost:8000/*", // Permission to talk to your API
    "https://mail.google.com/*"
  ],
  "background": {
    "service_worker": "background.js"
  }
}
```

### Step 2: Background Script (`background.js`)
This script listens for download events.
```javascript
chrome.downloads.onCreated.addListener((downloadItem) => {
    // 1. Pause Download
    chrome.downloads.pause(downloadItem.id);
    
    // 2. Determine risk (quick check)
    // In a real app, you would fetch the file blob, but for now we scan the URL
    fetch('http://localhost:8000/api/v1/malware/scan_url', {
        method: 'POST',
        body: JSON.stringify({ url: downloadItem.url })
    })
    .then(response => response.json())
    .then(verdict => {
        if (verdict.is_safe) {
            chrome.downloads.resume(downloadItem.id);
        } else {
            chrome.downloads.cancel(downloadItem.id);
            chrome.notifications.create({
                type: 'basic',
                title: 'Malware Blocked',
                message: `ThreatForgeAI blocked a malicious download from ${downloadItem.url}`
            });
        }
    });
});
```

### Step 3: Content Script (`gmail_scanner.js`)
Runs on Gmail to find threats.
```javascript
// Scan all links in email body
const links = document.querySelectorAll('a');
links.forEach(link => {
    // Send to your phishing API
    checkPhishing(link.href).then(isPhishing => {
        if (isPhishing) {
            link.style.border = "2px solid red";
            link.style.backgroundColor = "#ffcccc";
            link.title = "ThreatForgeAI: DANGEROUS LINK";
            link.addEventListener('click', (e) => e.preventDefault()); // Block click
        }
    });
});
```
